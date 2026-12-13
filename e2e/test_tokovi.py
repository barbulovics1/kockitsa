"""Testi E2E glavnih uporabniških tokov KockiTse v brskalniku."""

from conftest import GESLO, odjava, prijava
from playwright.sync_api import Page, expect


def izberi_komplet(page: Page, iskanje: str, komplet: str):
    """Izbere komplet iz kataloga v polju s predlogi (najprej iskanje, nato celotno ime)."""
    polje = page.locator("#set")
    polje.fill(iskanje)
    expect(page.locator("#sets option", has_text=komplet)).to_have_count(1)
    polje.fill(komplet)
    expect(page.locator("#chosen")).to_contain_text(komplet)


def test_registracija_prijava_in_odjava(page: Page):
    page.goto("/register.html")
    page.get_by_label("Ime").fill("Ana")
    page.get_by_label("E-pošta").fill("ana@e2e.si")
    page.get_by_label("Geslo").fill(GESLO)
    page.get_by_label("kupec").check()
    page.get_by_role("button", name="Registriraj se").click()
    page.wait_for_url("**/login.html")

    prijava(page, "ana@e2e.si")
    page.reload()
    expect(page.locator("#header .user")).to_contain_text("Ana (kupec)")
    expect(page.locator("#header nav")).to_contain_text("Moja iskanja")

    odjava(page)
    page.goto("/iskanja.html")
    page.wait_for_url("**/login.html")


def test_prodajalec_odda_oglas_in_ga_najde_med_svojimi(page: Page, api):
    api("Miha", "seller")
    prijava(page, "miha@e2e.si")
    page.get_by_role("link", name="Oddaj oglas").click()
    izberi_komplet(page, "Galaxy", "10497-1 Galaxy Explorer")
    page.get_by_label("nov").check()
    page.get_by_label("Cena (€) *").fill("59.90")
    page.get_by_role("button", name="Oddaj v pregled").click()
    expect(page.locator("#toast")).to_have_text("Oglas je oddan v pregled.")

    # Počakamo, da se nova stran naloži, šele nato jo osvežimo
    page.get_by_role("link", name="Moji oglasi").click()
    page.wait_for_url("**/moji-oglasi.html")
    page.reload()
    vrstica = page.locator("#mine tr", has_text="Galaxy Explorer")
    expect(vrstica).to_contain_text("v pregledu")
    expect(vrstica).to_contain_text("59,90")


def test_odobritev_rezervacija_in_potrditev_prodaje(page: Page, api):
    prodajalec = api("Miha", "seller")
    prodajalec.post("/listings", json={"set_id": 2, "condition": "sealed", "price": "120"})
    api("Ana", "buyer")

    prijava(page, "admin@e2e.si")
    page.get_by_role("link", name="Oglasi v pregledu").click()
    page.get_by_role("button", name="Odobri").click()
    expect(page.locator("#toast")).to_have_text("Oglas je objavljen.")
    odjava(page)

    prijava(page, "ana@e2e.si")
    vrstica = page.locator("#listings tr", has_text="Medieval Castle")
    vrstica.get_by_role("button", name="Rezerviraj").click()
    expect(page.locator("#reserved")).to_contain_text("miha@e2e.si")
    page.reload()
    expect(page.locator("#listings")).to_contain_text("Ni objavljenih oglasov.")
    odjava(page)

    prijava(page, "miha@e2e.si")
    page.goto("/moji-oglasi.html")
    vrstica = page.locator("#mine tr", has_text="Medieval Castle")
    expect(vrstica).to_contain_text("ana@e2e.si")
    # Počakamo na odgovor strežnika, sicer reload prekine zahtevek za potrditev prodaje
    with page.expect_response(lambda odgovor: odgovor.request.method != "GET"):
        vrstica.get_by_role("button", name="Potrdi prodajo").click()
    page.reload()
    expect(page.locator("#mine tr", has_text="Medieval Castle")).to_contain_text("prodan")


def test_shranjeno_iskanje_najde_objavljen_oglas(page: Page, api):
    api("Ana", "buyer")
    prijava(page, "ana@e2e.si")
    page.get_by_role("link", name="Moja iskanja").click()
    izberi_komplet(page, "Corvette", "10321-1 Corvette")
    page.get_by_label("Najvišja cena (€) *").fill("100")
    page.get_by_label("nov").check()
    page.get_by_role("button", name="Shrani iskanje").click()
    expect(page.locator("#active")).to_contain_text("Corvette")

    prodajalec = api("Miha", "seller")
    oglas = prodajalec.post("/listings", json={"set_id": 3, "condition": "new", "price": "80"}).json()
    skrbnik = api("Skrbnik", "buyer")
    skrbnik.post("/login", json={"email": "admin@e2e.si", "password": GESLO})
    skrbnik.post(f"/listings/{oglas['id']}/approve")

    page.reload()
    expect(page.locator("#header nav")).to_contain_text("Moja iskanja (1)")
    expect(page.locator("#active")).to_contain_text("Miha")
    expect(page.locator("#active")).to_contain_text("80,00")


def test_umik_objavljenega_oglasa(page: Page, api):
    prodajalec = api("Miha", "seller")
    oglas = prodajalec.post("/listings", json={"set_id": 1, "condition": "used", "price": "40"}).json()
    skrbnik = api("Skrbnik", "buyer")
    skrbnik.post("/login", json={"email": "admin@e2e.si", "password": GESLO})
    skrbnik.post(f"/listings/{oglas['id']}/approve")

    prijava(page, "miha@e2e.si")
    expect(page.locator("#listings")).to_contain_text("Galaxy Explorer")
    page.goto("/moji-oglasi.html")
    page.once("dialog", lambda dialog: dialog.accept())
    page.get_by_role("button", name="Umakni oglas").click()
    expect(page.locator("#toast")).to_have_text("Oglas je umaknjen.")

    page.reload()
    vrstica = page.locator("#mine tr", has_text="Galaxy Explorer")
    expect(vrstica).to_contain_text("umaknjen")
    expect(vrstica.get_by_role("button")).to_have_count(0)
    page.goto("/")
    expect(page.locator("#listings")).to_contain_text("Ni objavljenih oglasov.")