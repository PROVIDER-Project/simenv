"""A shortage at a Brazilian port reaches Europe after the sea transit time."""

import pytest
from test_economic_config import SHIPPED, model_for

from provider_simenv.model import SupplyChainModel

LANE = "sea_transport_santos_port__rotterdam_port"


def test_halved_harvest_reaches_rotterdam_after_the_transit_time(monkeypatch):
    monkeypatch.setattr(SupplyChainModel, "_event_registry", None, raising=False)
    model = model_for(SHIPPED, monkeypatch)
    farm = model.brazil_farms.agents[0]
    harvest = farm.base_yield
    santos = model.santos_port.agents[0]
    lane = getattr(model, LANE).agents[0]
    mill = model.eu_oil_mills.agents[0]
    transit = lane.transit_steps
    assert transit > 0
    shock = range(3, 7)
    arrival = range(3 + transit, 7 + transit)
    for t in range(arrival.stop + 2):
        farm.base_yield = harvest / 2 if t in shock else harvest
        before = lane.quantity_in_transit
        model._do_step(t)
        if t == 0:
            price = lane.unit_price
        assert santos.quantity_available == pytest.approx(35. if t in shock else 70.)
        assert lane.quantity_available == pytest.approx(35. if t in arrival else 70.)
        assert mill.input_received == pytest.approx(250. if t in arrival else 300.)
        if t > 0:
            assert before + model.delivered(santos, lane) == pytest.approx(
                lane.quantity_in_transit + lane.quantity_available)
        if t in arrival:
            assert lane.unit_price > price
        else:
            assert lane.unit_price == pytest.approx(price)
        assert model.overdrawn_suppliers() == []


def test_a_tick_0_shock_reaches_rotterdam_after_the_transit_time(monkeypatch):
    """The opening pipeline is priced from the unshocked warm-up, so a shock
    on tick 0 changes neither price nor quantity before its cargo unloads."""
    monkeypatch.setattr(SupplyChainModel, "_event_registry", None, raising=False)
    calm, shocked = (model_for(SHIPPED, monkeypatch) for _ in range(2))
    farm = shocked.brazil_farms.agents[0]
    harvest = farm.base_yield
    lanes = [getattr(model, LANE).agents[0] for model in (calm, shocked)]
    transit = lanes[1].transit_steps
    for t in range(transit + 2):
        farm.base_yield = harvest / 2 if t == 0 else harvest
        calm._do_step(t)
        shocked._do_step(t)
        normal, lane = lanes
        if t == transit:
            assert lane.quantity_available == pytest.approx(35.)
            assert normal.quantity_available == pytest.approx(70.)
            assert lane.unit_price > normal.unit_price + 1e-6
        else:
            assert lane.quantity_available == pytest.approx(70.)
            assert lane.unit_price == pytest.approx(normal.unit_price)


def test_a_shift_with_cargo_at_sea_does_not_stack_orders(monkeypatch):
    monkeypatch.setattr(SupplyChainModel, "_event_registry", None, raising=False)
    model = model_for(SHIPPED, monkeypatch)
    farm = model.brazil_farms.agents[0]
    harvest = farm.base_yield
    us = model.us_wholesaler.agents[0]
    lane = model.sea_transport_us_gulf_ports__rotterdam_port.agents[0]
    rotterdam = model.rotterdam_port.agents[0]
    mill = model.eu_oil_mills.agents[0]
    ordered = rotterdam.baseline_orders[lane.key]
    needed = sum(mill.baseline_orders.values())
    shifted, extra = [], 0.
    for t in range(45):
        farm.base_yield = harvest / 2 if t >= 3 else harvest
        model._do_step(t)
        if t == 1:
            us.quantity_available += 200.  # holds 200 more than its buyers ordered
        assert model.overdrawn_suppliers() == []
        assert mill.input_received <= needed + 1e-9
        shifted.append(rotterdam.last_orders[lane.key] - ordered)
        extra += model.delivered(lane, rotterdam) - ordered
    assert max(shifted) > 0
    assert shifted[-1] == pytest.approx(0.)
    assert extra == pytest.approx(200.)
