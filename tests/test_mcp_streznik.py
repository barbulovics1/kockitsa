import asyncio
import importlib.util
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from mcp.server.mcpserver.exceptions import ToolError

from backend.main import app

# strežnik MCP je v mapi mcp-server/ (z vezajem), zato ga naložimo neposredno iz datoteke
POT = Path(__file__).parent.parent / "mcp-server" / "server.py"
_spec = importlib.util.spec_from_file_location("mcp_streznik", POT)
streznik = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(streznik)


def klic(orodje, **argumenti):
    """Pokliče orodje MCP in vrne njegov rezultat kot podatke Python."""
    rezultat = asyncio.run(streznik.mcp.call_tool(orodje, argumenti))
    assert not rezultat.is_error, rezultat.content
    if rezultat.structured_content is not None:
        # seznami so oviti v ključ »result«
        return rezultat.structured_content.get("result", rezultat.structured_content)
    return json.loads(rezultat.content[0].text)


@pytest.fixture(autouse=True)
def agent(monkeypatch):
    """Ustvari račun agenta (prodajalec) in strežnik MCP poveže z backendom prek TestClient."""
    monkeypatch.setenv("KOCKITSA_AGENT_EMAIL", "agent@test.si")
    monkeypatch.setenv("KOCKITSA_AGENT_PASSWORD", "geslo-agenta")
    TestClient(app).post(
        "/register", json={"name": "Agent", "email": "agent@test.si", "password": "geslo-agenta", "role": "seller"}
    )
    monkeypatch.setattr(streznik, "backend", streznik.Backend(TestClient(app)))


def test_mcp_ima_orodja_za_branje_in_pisanje_ter_vire():
    orodja = {o.name for o in asyncio.run(streznik.mcp.list_tools())}
    branje = {"search_listings", "list_themes", "search_sets", "my_listings"}
    assert branje | {"create_listing", "withdraw_listing"} <= orodja
    viri = {str(v.uri) for v in asyncio.run(streznik.mcp.list_resources())}
    assert viri == {"kockitsa://podatkovni-model", "kockitsa://pravila-oglasov"}


def test_mcp_oddaja_in_umik_oglasa():
    komplet = klic("search_sets", query="Galaxy")[0]
    oglas = klic("create_listing", set_id=komplet["id"], condition="new", price=45.5, description="Nerabljen")
    assert oglas["status"] == "pending"
    assert klic("my_listings")[0]["status"] == "pending"
    klic("withdraw_listing", listing_id=oglas["id"])
    assert klic("my_listings")[0]["status"] == "withdrawn"


def test_mcp_iskanje_objavljenih_oglasov_s_filtri(admin):
    for komplet, cena in [(1, 30), (2, 80)]:
        oglas = klic("create_listing", set_id=komplet, condition="used", price=cena)
        admin.post(f"/listings/{oglas['id']}/approve")
    assert klic("list_themes") == ["Creator", "Icons"]
    najdeni = klic("search_listings", theme="Icons", max_price=50)
    assert [(o["set_number"], float(o["price"])) for o in najdeni] == [("10497-1", 30.0)]


@pytest.mark.parametrize(
    ("orodje", "argumenti"),
    [
        ("search_listings", {"min_price": 50, "max_price": 10}),
        ("search_listings", {"condition": "rabljen"}),
        ("search_listings", {"min_price": 0}),
        ("search_sets", {"query": "x"}),
        ("create_listing", {"set_id": 1, "condition": "new", "price": 12.345}),
        ("create_listing", {"set_id": 0, "condition": "new", "price": 10}),
        ("withdraw_listing", {"listing_id": -1}),
    ],
)
def test_mcp_zavrne_neveljavne_vhode(orodje, argumenti):
    with pytest.raises(ToolError):
        asyncio.run(streznik.mcp.call_tool(orodje, argumenti))


def test_mcp_posreduje_napako_backenda():
    with pytest.raises(ToolError, match="409"):
        asyncio.run(streznik.mcp.call_tool("withdraw_listing", {"listing_id": 999}))


def test_mcp_brez_poverilnic_agenta(monkeypatch):
    monkeypatch.delenv("KOCKITSA_AGENT_PASSWORD")
    with pytest.raises(ToolError, match="KOCKITSA_AGENT_PASSWORD"):
        asyncio.run(streznik.mcp.call_tool("my_listings", {}))


def test_mcp_vir_pravila_oglasov():
    vsebina = asyncio.run(streznik.mcp.read_resource("kockitsa://pravila-oglasov"))[0].content
    assert "withdrawn" in vsebina