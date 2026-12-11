"""
Simulation orchestrator

The Model is the top-level Melodie object.
Melodie calls three methods in fixed order:

    1. create(): instantiate all Melodie objects
    2. setup(): additional initialisation logic after creation
    3. run(): the simulation loop

Step order each timestep (derived, not hardcoded):
    1. Apply the day's shock scales to every bound parameter.
    2. Step each roster list in flow-graph order (topology.execution_order),
       so a list runs only after the upstream lists it consumes: producers as
       sources, then transports, processors, traders and consumers along the
       derived wiring. Region and route are not named here — they come from
       the PDL roster.
    3. Environment      aggregate global state and update prices.
    4. DataCollector    record the snapshot.
"""
import logging
from copy import deepcopy
from Melodie import Model
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar, NamedTuple
from .event_tracker import EventTracker
from .topology import build_roster
from .environment import SupplyChainEnvironment
from .data_collector import SupplyChainDataCollector
from .tick_writer import TickWriter

if TYPE_CHECKING:
    from .agents.base import SupplyChainAgent


class _Order(NamedTuple):
    buyer: "SupplyChainAgent"
    quantity: float
    product: str


logger = logging.getLogger(__name__)

DEFAULT_PDL = Path(__file__).parent / "scenarios" / "s1-soja.pdl.yaml"


class SupplyChainModel(Model):
    _tick_writer: ClassVar[TickWriter]
    _run_id: ClassVar[str]

    def create(self):
        """
        Instantiate the env, data collector, and one AgentList per roster archetype.
        Replaces the old hardcoded create_agent_list calls.
        """
        self.environment = self.create_environment(SupplyChainEnvironment)
        self.data_collector = self.create_data_collector(SupplyChainDataCollector)

        # PDL-driven roster: one AgentList per archetype, bound to its model
        # attribute name (self.brazil_farms, ...) so the rest of the model still
        # references lists by name. Replaces the old 16 hardcoded calls.
        self._roster = build_roster(self._roster_pdl_path())
        for entry in self._roster:
            arc = entry.archetype
            if hasattr(self, arc.name):
                raise ValueError(f"entity id {arc.name!r} collides with a model attribute. Rename the entity")
            setattr(self, arc.name, self.create_agent_list(arc.agent_class))


    def _roster_pdl_path(self) -> str:
        """
        PDL the roster is derived from: the class _pdl_path set by execution.py for a
        swapped PDL, else the shipped scenario so the model runs standalone.
        """
        return getattr(self.__class__, "_pdl_path", str(DEFAULT_PDL))


    def setup(self):
        """
        Populate every AgentList in the derived roster with one agent per roster
        entry, assign roles, and apply each archetype's declared params —
        bindings, literal attrs, and scenario-sourced attrs — so agents carry no
        role-specific init. A warm-up tick then measures what each buyer takes from
        each supplier and leaves the agents as they were.
        """
        for entry in self._roster:
            arc = entry.archetype
            agent_list = getattr(self, arc.name)
            agent_list.setup_agents(1)
            # entity-driven capacity binding: an agent reads its own entity's supply shock.
            capacity_key = (entry.entity_ids[0], "supply") if len(entry.entity_ids) == 1 else None
            origin = entry.entity_ids[0] if len(entry.entity_ids) == 1 else ""
            bindings = arc.params.get("bindings", {})
            attrs = arc.params.get("attrs", {})
            scenario_attrs = arc.params.get("scenario_attrs", {})
            for agent in agent_list.agents:
                agent.role = arc.role
                agent.list_name = arc.name
                agent.origin = origin
                agent.binding = dict(bindings)   # per-agent copy of the declared slots
                for attr, value in attrs.items():
                    setattr(agent, attr, value)
                for attr, scenario_attr in scenario_attrs.items():
                    setattr(agent, attr, getattr(self.scenario, scenario_attr))
                agent.post_setup()
                if capacity_key is not None:
                    agent.binding = {**agent.binding, "capacity": capacity_key}

        self._prev_shock_scales: dict[tuple[str, str], float] = {}
        self._prev_active_events: set[str] = set()
        self._heartbeat_interval: int = 30

        # Flow wiring and step order, both derived from the PDL graph. A new
        # producer region in a swapped PDL wires in here with no code change.
        from .topology import build_flow_adjacency, execution_order
        self._flow_adjacency = build_flow_adjacency(self._roster_pdl_path())
        self._execution_order: list[str] = execution_order(self._flow_adjacency)
        self._inherit_products()
        self._check_products()
        self._deliveries: dict[int, list] = {}
        self._shipped: dict[int, float] | None = None
        self._links: dict[tuple[int, int], list] = {}
        self._orders: dict[int, list] = {}
        self._next_orders: dict[int, list] = {}
        self._baseline: dict[int, list] = {}
        self._warming = False
        self._warm_up()


    def upstream_parts(self, name: str) -> list:
        """Active upstream lists feeding `name`, one per source, in flow order.
        Kept ungrouped for callers that need per-source totals."""
        return [getattr(self, src).filter(lambda a: a.active)
                for src in self._flow_adjacency.get(name, ())]

    def upstream(self, name: str):
        """Active upstream agents feeding `name`, concatenated in flow order.
        None if `name` is a source node (e.g. a producer)."""
        combined = None
        for part in self.upstream_parts(name):
            combined = part if combined is None else combined + part
        return combined

    def active_recipients(self, name: str) -> int:
        """Active agents in the lists `name` delivers to, the ones that share
        its output."""
        return sum(
            len(getattr(self, dst).filter(lambda a: a.active))
            for dst, sources in self._flow_adjacency.items()
            if name in sources
        )

    def _inherit_products(self) -> None:
        """Give every transport the product of its sources, in flow order so a chain of
        transports passes it on. Sources with different products are an error."""
        from .agents import Transport
        for name in self._execution_order:
            agents = getattr(self, name).agents
            if not agents or not isinstance(agents[0], Transport):
                continue
            products = {source.product for source_name in self._flow_adjacency.get(name, ())
                        for source in getattr(self, source_name).agents if source.product}
            if len(products) > 1:
                raise ValueError(f"transport {name!r} would carry {sorted(products)}, "
                                 f"one product per link")
            for agent in agents:
                agent.product = next(iter(products), "")

    def _check_products(self) -> None:
        """Every supplier of a trader ships the trader's product and every supplier
        of a process ships what it takes. Only a process turns one product into
        another."""
        from .agents import Process, Trader
        for name, sources in self._flow_adjacency.items():
            agents = getattr(self, name).agents
            if not agents or not isinstance(agents[0], (Trader, Process)):
                continue
            if isinstance(agents[0], Process):
                expected = agents[0].input_product
            else:
                expected = agents[0].product
            if not expected:
                continue
            for source_name in sources:
                for source in getattr(self, source_name).agents:
                    if source.product and source.product != expected:
                        raise ValueError(
                            f"{name!r} takes {expected!r}, but {source_name!r} "
                            f"ships {source.product!r}",
                        )

    def _warm_up(self) -> None:
        """Run one tick on the take rules without shocks or recording, keep what each
        buyer took from each supplier as its baseline order and restore every agent."""
        agents = [agent for agent_list in self._all_agent_lists() for agent in agent_list.agents]
        before = [deepcopy(agent._state()) for agent in agents]
        self._warming = True
        for name in self._execution_order:
            getattr(self, name).method_foreach('step', ())
        self._warming = False
        pipelines = self._opening_pipelines()
        for source, buyer, quantity, product in self._links.values():
            self._baseline.setdefault(id(buyer), []).append((source, quantity))
            self._orders.setdefault(id(source), []).append(
                _Order(buyer, quantity, product),
            )
        for agent, state in zip(agents, before):
            for name, value in state.items():
                setattr(agent, name, value)
        for agent in agents:
            links = self._baseline.get(id(agent))
            if links:
                agent.seed_orders(links)
        for agent, slots in pipelines:
            agent.in_transit = slots
        self._deliveries = {}
        self._links = {}

    def _opening_pipelines(self) -> list:
        """The opening transit slots of every transport that delays, from the
        warm-up: what its buyers took, at what it paid for its own load. Tick-0
        shocks therefore reach the buyers only after the transit time."""
        from .agents import Transport
        pipelines = []
        for agent_list in self._all_agent_lists():
            for agent in agent_list.agents:
                if not (isinstance(agent, Transport) and agent.transit_delay
                        and agent.transit_steps > 0):
                    continue
                loads = [(source.unit_price, quantity)
                         for source, buyer, quantity, _ in self._links.values()
                         if buyer is agent]
                loaded = sum(quantity for _, quantity in loads)
                if loaded <= 0:
                    continue  # the agent seeds itself from its first step
                price = sum(p * quantity for p, quantity in loads) / loaded
                ordered = sum(quantity
                              for source, _, quantity, _ in self._links.values()
                              if source is agent)
                pipelines.append((agent, [
                    {"quantity": ordered, "value": ordered * price}
                    for _ in range(agent.transit_steps)
                ]))
        return pipelines


    def _collect_snapshot(self) -> dict:
        """
        Headline prices/volumes for console logging, derived from the run's flow
        graph: producers are the source lists, ports the lists feeding a sea crossing.
        """
        from .topology import producer_lists, export_port_lists

        role_of = {e.archetype.name: e.archetype.role for e in self._roster}
        producers = producer_lists(self._flow_adjacency)
        ports = export_port_lists(self._flow_adjacency, self._roster)

        def vw_price(name: str) -> float:
            active = getattr(self, name).filter(lambda a: a.active)
            vol = sum(a.quantity_available for a in active)
            return (sum(a.unit_price * a.quantity_available for a in active) / vol) if vol > 0 else 0.0

        def volume(name: str) -> float:
            return sum(a.quantity_available for a in getattr(self, name).filter(lambda a: a.active))

        # label by role when unique among producers, else by list name.
        role_n = {r: sum(1 for n in producers if role_of.get(n, n) == r)
                  for r in {role_of.get(n, n) for n in producers}}

        def plabel(name: str) -> str:
            role = role_of.get(name, name)
            return (role if role_n[role] == 1 else name).upper()

        port_role_n = {
            role: sum(1 for name in ports if role_of.get(name, name) == role)
            for role in {role_of.get(name, name) for name in ports}
        }

        def port_label(name: str) -> str:
            role = role_of.get(name, name)
            return (role if port_role_n[role] == 1 else name).upper()

        return {
            "producers": {plabel(n): vw_price(n) for n in producers},
            "ports": {port_label(n): volume(n) for n in ports},
            "soy_px": self.environment.soy_price,
            "feed_px": self.environment.feed_price,
            "supply": self.environment.total_soy_supply,
            "n_active_shocks": sum(1 for v in self.environment.shock_scales.values() if v > 0),
        }


    def _log_event(self, t: int, direction: str, key: tuple[str, str], snap: dict):
        """
        Emit one line per shock state transition.
        """
        entity, field = key
        label = f"{entity}/{field}"
        value = self.environment.get_effective_value(entity, field)
        if direction == "ON":
            pct = (value - 1.0) * 100
            sign = "+" if pct > 0 else ""
            logger.debug(" ▸ DAY %03d ON %-28s %.2f (%s%.0f%%)", t, label, value, sign, pct)
        else:
            logger.debug(" ▸ DAY %03d OFF %-28s → 1.00", t, label)


    def _log_hearbeat(self, t: int, snap: dict):
        """
        Periodic state summary.
        """
        prod = " ".join(f"{k}={v:.0f}" for k, v in snap["producers"].items())
        logger.debug(
            " ... day %03d   shocks=%d  %s soy=%.0f feed=%.0f supply=%.0ft",
            t, snap['n_active_shocks'], prod, snap['soy_px'], snap['feed_px'], snap['supply'],
        )


    def _log_scenario_summary(self, id_scenario: int, total_days: int):
        """
        End-of-scenario summary.
        """
        snap = self._collect_snapshot()
        n_shocks = snap["n_active_shocks"]
        prod = "  ".join(f"{k}={v:.0f}" for k, v in snap["producers"].items())
        ports = "  ".join(f"{k}={v:.0f}t" for k, v in snap["ports"].items())
        prices_line = f"  Final prices: {prod}  soy={snap['soy_px']:.0f}  feed={snap['feed_px']:.0f}"
        supply_line = f"  Final supply: {snap['supply']:.0f}t  {ports}"
        logger.info(
            "Scenario %s complete\n"
            "  ┌─ Scenario %s complete ─%s┐\n"
            "  │  Days: %d  |  Active shocks remaining: %-21s│\n"
            "  │%-63s│\n"
            "  │%-63s│\n"
            "  └%s┘",
            id_scenario, id_scenario, '─' * 50,
            total_days, n_shocks,
            prices_line, supply_line,
            '─' * 63,
        )

    def book_delivery(
        self, source, quantity: float, buyer=None, product: str | None = None,
    ) -> None:
        """Record the quantity and product delivered in the current tick."""
        booked = self._deliveries.setdefault(id(source), [source, 0.0])
        booked[1] += quantity
        if buyer is not None:
            link = self._links.setdefault(
                (id(source), id(buyer)),
                [
                    source, buyer, 0.0,
                    source.product if product is None else product,
                ],
            )
            link[2] += quantity

    def delivered(self, source, buyer) -> float:
        """What `source` delivered to `buyer` in the current tick."""
        link = self._links.get((id(source), id(buyer)))
        return link[2] if link else 0.0

    def delivered_product(self, source, buyer) -> str | None:
        link = self._links.get((id(source), id(buyer)))
        return link[3] if link else None

    def spare_for(self, source, buyer) -> float:
        """The part of `source`'s spare this tick that falls to `buyer`."""
        return self._share_for(getattr(source, "_spare", 0.0), source, buyer)

    def incoming_for(self, source, buyer) -> float:
        """The part of what is on its way through `source` this tick that falls to
        `buyer`."""
        return self._share_for(getattr(source, "_incoming", 0.0), source, buyer)

    def _share_for(self, amount, source, buyer) -> float:
        """Split `amount` by what each buyer ordered from `source`, equally when
        nobody ordered."""
        if amount <= 0:
            return 0.0
        orders = [(other, quantity) for other, quantity in self.orders_for(source) or []
                  if other.active]
        total = sum(quantity for _, quantity in orders)
        if total > 0:
            ordered = sum(quantity for other, quantity in orders if other is buyer)
            return amount * ordered / total
        buyers = {id(other) for other, _ in orders}
        return amount / len(buyers) if id(buyer) in buyers else 0.0

    def place_order(
        self, buyer, source, quantity: float, product: str | None = None,
    ) -> None:
        """Record the quantity and product ordered for the next tick. An order to a
        supplier that ships a product has to name one, so a missing label is never
        filled in from the supplier."""
        if product is None and source.product:
            raise ValueError(
                f"order from {buyer.list_name} to {source.list_name} names no "
                f"product, expected {source.product!r}",
            )
        self._next_orders.setdefault(id(source), []).append(
            _Order(buyer, quantity, product or ""),
        )

    def orders_for(self, agent) -> list | None:
        """What each buyer ordered from `agent` in the previous tick as (buyer, quantity),
        or None during the warm-up."""
        if self._warming:
            return None
        return [
            (order.buyer, order.quantity)
            for order in self._orders.get(id(agent), [])
        ]

    def order_product_for(self, source, buyer) -> str:
        return next(
            (
                order.product
                for order in self._orders.get(id(source), [])
                if order.buyer is buyer
            ),
            "",
        )

    def baseline_orders(self, buyer) -> list:
        """What `buyer` took from each supplier in the warm-up, as (supplier, quantity)."""
        return self._baseline.get(id(buyer), [])

    def shipped_last_tick(self, agent) -> float | None:
        """What buyers took from `agent` in the previous tick, or None on the first tick."""
        if self._shipped is None:
            return None
        return self._shipped.get(id(agent), 0.0)

    def overdrawn_suppliers(self, tolerance: float = 1e-9) -> list[tuple[str, float, float]]:
        """Suppliers whose buyers took more this tick than they had available,
        as (list name, taken, available)."""
        return [
            (source.list_name, taken, source.quantity_available)
            for source, taken in self._deliveries.values()
            if taken > source.quantity_available + tolerance * max(1.0, source.quantity_available)
        ]

    def _do_step(self, t: int) -> None:
        """
        Execute one simulation step at period t. Shared by run() and run_stepwise().
        """
        self._shipped = None if t == 0 else {
            key: taken for key, (_, taken) in self._deliveries.items()
        }
        self._deliveries = {}
        self._links = {}
        self.environment.update_shock_scales(t)

        # tracker event logging
        tracker = self.environment._tracker
        if tracker is not None:
            current_events = tracker.get_active_event_ids()
            activated = current_events - self._prev_active_events
            expired = self._prev_active_events - current_events

            for eid in sorted(activated):
                edef = tracker._events.get(eid)
                reason = f"condition: {edef.condition}" if edef and edef.condition else "unconditional"
                if edef and edef.impacts:
                    impact_str = " -> " + ", ".join(
                        f"{edef.entity}/{f}={v:.2f}" for f, v in edef.impacts.items()
                    )
                else:
                    impact_str = ""
                dur_str = f", expires day {t + edef.duration}" if edef and edef.duration > 0 else ", permanent"
                logger.debug(" © DAY %03d EVENT ON %-35s (%s%s%s)", t, eid, reason, impact_str, dur_str)
            for eid in sorted(expired):
                logger.debug(" ® DAY %03d EVENT OFF %-35s (duration elapsed)", t, eid)

            self._prev_active_events = current_events

        # Step each list after its upstream sources, in the order derived from
        # the wiring graph (topology.execution_order, cached in setup).
        for name in self._execution_order:
            getattr(self, name).method_foreach('step', ())

        # Global state update
        self.environment.step()

        # --- Event-based logging ---
        snap = self._collect_snapshot()
        current_scales = dict(self.environment.shock_scales)

        # detect shock state transitions
        for key, scale in current_scales.items():
            prev = self._prev_shock_scales.get(key, 0.0)
            if prev == 0.0 and scale > 0.0:
                self._log_event(t, "ON", key, snap)
            elif prev > 0.0 and scale == 0.0:
                self._log_event(t, "OFF", key, snap)

        self._prev_shock_scales = current_scales

        # heartbeat every N days + always on day 0
        if t == 0 or t % self._heartbeat_interval == 0:
            self._log_hearbeat(t, snap)

        # Record snapshot
        self.data_collector.collect(t)

        tick_writer = getattr(self.__class__, "_tick_writer", None)
        if tick_writer is not None:
            tick_writer.write_tick(
                self,
                id_scenario=self.scenario.id,
                run_id=self.__class__._run_id,
                t=t,
            )

        self._orders, self._next_orders = self._next_orders, {}


    def _init_event_tracker(self) -> None:
        """
        Attach the EventTracker for PDL runs. No-op in static / non-PDL mode.
        Shard by run() and run_stepwise().
        """
        if getattr(self.scenario, "id", 0) == 0:
            return  # baseline: no conditional events (no-shock)
        registry = getattr(self.__class__, "_event_registry", None)
        if registry is not None:
            self.environment._tracker = EventTracker(
                events=registry["events"],
                timeline=registry["timeline"],
            )

    def _all_agent_lists(self) -> list:
        """Every AgentList in the model, from the PDL-derived roster. Order is
        irrelevant; callers aggregate into sets/dicts."""
        return [getattr(self, entry.archetype.name) for entry in self._roster]

    def _crosscheck_bindings(self) -> None:
        """
        Warn (don't fail) when an agent is bound to a PDL (entity, field) the loaded
        scenario never shocks, so those agents run unshocked; surfaces region-swap typos.
        """
        tracker = self.environment._tracker
        if tracker is None:
            return  # baseline / non-PDL run: nothing to cross-check
        known = tracker.known_keys()

        bound: dict[tuple[str, str], set[str]] = {}
        for agent_list in self._all_agent_lists():
            for agent in agent_list.agents:
                for key in agent.binding.values():
                    bound.setdefault(key, set()).add(agent.role)

        for key, roles in sorted(bound.items()):
            if key not in known:
                entity, field = key
                roles_str = ", ".join(sorted(roles))
                logger.warning("binding %s/%s not shocked by loaded PDL - roles [%s] run unshocked", entity, field, roles_str)

    def run(self):
        """
        Main simulation loop, called by Melodie after create() and setup(): init
        tracker, cross-check bindings, step each period, then summarise and save.
        """
        self._init_event_tracker()
        self._crosscheck_bindings()
        for t in self.iterator(self.scenario.period_num):
            self._do_step(t)
            callback = getattr(self, "_progress_callback", None)
            if callback is not None:
                callback(self.scenario.id, t + 1)
        self._log_scenario_summary(self.scenario.id, self.scenario.period_num)
        self.data_collector.save()

    def run_stepwise(self):
            """
            Generator variant for external step-by-step control (e.g. RL agents).
            Yields a state snapshot dict after every step; the caller drives the loop.

            Does not open or close a run. A step is recorded to Postgres only when
            `_tick_writer` and `_run_id` are set on the class; the caller builds the
            writer, calls `open_run()` before the first step and `close_run()` after
            the last, as `execution.py` does. A writer set without an opened run fails at
            the first step with an error saying no run was opened. Without a writer,
            nothing is recorded.
            """
            self._init_event_tracker()
            self._crosscheck_bindings()

            for t in range(self.scenario.period_num):
                self._do_step(t)
                yield {
                    "step": t,
                    "shock_scale": self.environment.shock_scale,
                    "soy_price": self.environment.soy_price,
                    "feed_price": self.environment.feed_price,
                    "total_soy_supply": self.environment.total_soy_supply,
                    "transport_utilisation": self.environment.transport_utilisation,
                }
