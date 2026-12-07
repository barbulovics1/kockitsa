import pytest
from fastapi.testclient import TestClient

from backend.main import app

# v katalogu iz conftest.py: komplet 1 ima temo Icons, komplet 2 temo Creator


def oddan(prodajalec, komplet, stanje, cena):
    """Odda oglas, ki ostane v pregledu; vrne njegov id."""
    return prodajalec.post("/listings", json={"set_id": komplet, "condition": stanje, "price": cena}).json()["id"]


def objavljen(prodajalec, admin, komplet, stanje, cena):
    """Odda oglas in ga administrator odobri; vrne njegov id."""
    oglas = oddan(prodajalec, komplet, stanje, cena)
    admin.post(f"/listings/{oglas}/approve")
    return oglas


def najdeni(odgovor):
    assert odgovor.status_code == 200
    return {oglas["id"] for oglas in odgovor.json()}


@pytest.fixture
def oglasi(prodajalec, admin):
    """Štirje objavljeni oglasi z različno temo, stanjem in ceno."""
    return {
        "icons_nov_20": objavljen(prodajalec, admin, 1, "new", "20"),
        "icons_rabljen_50": objavljen(prodajalec, admin, 1, "used", "50"),
        "creator_nov_50": objavljen(prodajalec, admin, 2, "new", "50"),
        "creator_zapecaten_80": objavljen(prodajalec, admin, 2, "sealed", "80"),
    }


def test_brez_filtrov_so_prikazani_vsi_objavljeni_oglasi(oglasi):
    assert najdeni(TestClient(app).get("/listings")) == set(oglasi.values())


def test_filter_po_temi(oglasi):
    odgovor = TestClient(app).get("/listings", params={"theme": "Icons"})
    assert najdeni(odgovor) == {oglasi["icons_nov_20"], oglasi["icons_rabljen_50"]}
    assert {oglas["theme"] for oglas in odgovor.json()} == {"Icons"}


def test_prazen_filter_ne_omejuje_seznama(oglasi):
    assert najdeni(TestClient(app).get("/listings?theme=")) == set(oglasi.values())


def test_filter_po_stanju(oglasi):
    odgovor = TestClient(app).get("/listings", params={"condition": "used"})
    assert najdeni(odgovor) == {oglasi["icons_rabljen_50"]}


def test_meji_cene_sta_vkljucni(oglasi):
    odgovor = TestClient(app).get("/listings", params={"min_price": "20", "max_price": "50"})
    assert najdeni(odgovor) == {oglasi["icons_nov_20"], oglasi["icons_rabljen_50"], oglasi["creator_nov_50"]}


def test_vsi_filtri_hkrati(oglasi):
    odgovor = TestClient(app).get(
        "/listings", params={"theme": "Creator", "condition": "new", "min_price": "30", "max_price": "60"}
    )
    assert najdeni(odgovor) == {oglasi["creator_nov_50"]}


def test_noben_oglas_ne_ustreza_filtrom(oglasi):
    odgovor = TestClient(app).get("/listings", params={"theme": "Icons", "condition": "sealed"})
    assert odgovor.status_code == 200
    assert odgovor.json() == []


def test_filtrirani_seznam_vsebuje_samo_objavljene_oglase(prodajalec, kupec, admin):
    objavljen_oglas = objavljen(prodajalec, admin, 1, "new", "50")
    oddan(prodajalec, 1, "new", "50")
    rezerviran = objavljen(prodajalec, admin, 1, "new", "50")
    kupec.post(f"/listings/{rezerviran}/reserve")
    umaknjen = objavljen(prodajalec, admin, 1, "new", "50")
    prodajalec.post(f"/listings/{umaknjen}/withdraw")
    odgovor = TestClient(app).get(
        "/listings", params={"theme": "Icons", "condition": "new", "min_price": "50", "max_price": "50"}
    )
    assert najdeni(odgovor) == {objavljen_oglas}


@pytest.mark.parametrize(
    "filtri",
    [
        {"condition": "rabljen"},
        {"min_price": "0"},
        {"max_price": "-5"},
        {"min_price": "abc"},
        {"max_price": "12.345"},
    ],
)
def test_neveljavni_filtri_so_zavrnjeni(filtri):
    assert TestClient(app).get("/listings", params=filtri).status_code == 422


def test_najnizja_cena_visja_od_najvisje_je_zavrnjena():
    odgovor = TestClient(app).get("/listings", params={"min_price": "60", "max_price": "50"})
    assert odgovor.status_code == 422
    assert odgovor.json()["detail"] == "Najnižja cena ne sme biti višja od najvišje."


def test_teme_samo_objavljenih_oglasov_po_abecedi(prodajalec, admin):
    odjemalec = TestClient(app)
    oddan(prodajalec, 2, "new", "50")
    assert odjemalec.get("/listings/themes").json() == []
    objavljen(prodajalec, admin, 1, "new", "20")
    objavljen(prodajalec, admin, 1, "used", "30")
    objavljen(prodajalec, admin, 2, "new", "40")
    odgovor = odjemalec.get("/listings/themes")
    assert odgovor.status_code == 200
    assert odgovor.json() == ["Creator", "Icons"]


def test_rezervacija_filtriranega_oglasa(kupec, oglasi):
    filtri = {"theme": "Creator", "condition": "sealed"}
    [oglas] = kupec.get("/listings", params=filtri).json()
    assert kupec.post(f"/listings/{oglas['id']}/reserve").status_code == 200
    assert kupec.get("/listings", params=filtri).json() == []
