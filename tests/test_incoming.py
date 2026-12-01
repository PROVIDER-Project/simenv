"""What is on its way to a buyer reaches it through every transport, split like spare."""

import pytest
from test_economic_config import SHIPPED, model_for

from provider_simenv import topology
from provider_simenv.model import SupplyChainModel


def shipped(monkeypatch):
    monkeypatch.setattr(SupplyChainModel, "_event_registry", None, raising=False)
    return model_for(SHIPPED, monkeypatch)


def test_the_mill_sees_everything_at_sea_as_incoming(monkeypatch):
    model = shipped(monkeypatch)
    farm = model.brazil_farms.agents[0]
    harvest = farm.base_yield
    mill = model.eu_oil_mills.agents[0]
    ports = [model.rotterdam_port.agents[0], model.hamburg_port.agents[0]]
    lanes = [getattr(model, entry.archetype.name).agents[0] for entry in model._roster
             if entry.archetype.role == "sea_transport"]
    for t in range(30):
        farm.base_yield = harvest / 2 if t in range(3, 7) else harvest
        model._do_step(t)
        at_sea = sum(lane.quantity_in_transit for lane in lanes)
        assert at_sea > 0
        assert sum(model.incoming_for(port, mill) for port in ports) == pytest.approx(at_sea)


def test_incoming_is_split_between_buyers_like_spare(monkeypatch):
    model = shipped(monkeypatch)
    for t in range(2):
        model._do_step(t)
    brazil = model.brazil_wholesaler.agents[0]
    santos, paranagua = model.santos_port.agents[0], model.paranagua_port.agents[0]
    brazil._spare = brazil._incoming = 100.0
    assert model.incoming_for(brazil, santos) == pytest.approx(70.0)
    assert model.incoming_for(brazil, paranagua) == pytest.approx(30.0)
    assert model.incoming_for(brazil, santos) == model.spare_for(brazil, santos)


def test_without_transit_nothing_is_incoming(monkeypatch):
    monkeypatch.setitem(topology._SEA_TRANSPORT["attrs"], "transit_steps", 0)
    model = shipped(monkeypatch)
    for t in range(5):
        model._do_step(t)
    agents = [agent for agents in model._all_agent_lists() for agent in agents.agents]
    assert all(getattr(agent, "_incoming", 0.0) == 0.0 for agent in agents)
