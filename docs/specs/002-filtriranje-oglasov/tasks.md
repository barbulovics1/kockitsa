# Naloge: Filtriranje oglasov

Načrt: [plan.md](plan.md)

- [x] **T1** – Filtri v končni točki `GET /listings`
  - Datoteke: `backend/main.py` (skill `nova-api-tocka`)
  - Končano, ko: `approved_listings` sprejme neobvezne `theme`, `condition` (`Literal`), `min_price` in `max_price`
    (`Query(None, gt=0, max_digits=10, decimal_places=2)`); prazen `theme` šteje kot neizpolnjen; pri
    `min_price > max_price` vrne `HTTPException(422, "Najnižja cena ne sme biti višja od najvišje.")`; SQL je statičen
    niz s pogoji `(%s::… IS NULL OR …)` in ohrani `l.status = 'approved'`; brez parametrov je odgovor enak kot doslej;
    `ruff check .` je uspešen.
- [x] **T2** – Končna točka `GET /listings/themes`
  - Datoteke: `backend/main.py` (skill `nova-api-tocka`)
  - Končano, ko: točka brez prijave vrne seznam nizov `SELECT DISTINCT s.theme … WHERE l.status = 'approved' ORDER BY s.theme`;
    `ruff check .` je uspešen.
- [x] **T3** – Testi pytest za filtre in teme
  - Datoteke: `tests/test_filtri.py` (nova; skill `pisanje-testov`)
  - Končano, ko: enajst testov iz plan.md (SK-2, SK-3, SK-4, SK-7, SK-8) obstaja in `pytest` je zelen.
- [x] **T4** – Slog obrazca s filtri
  - Datoteke: `frontend/style.css`
  - Končano, ko: razred `.filters` postavi polja in gumba vodoravno s prelomom na ozkem zaslonu (`flex-wrap`),
    oznake so oblikovane kot pri `.form label`.
- [x] **T5** – Obrazec s filtri in seznam tem na začetni strani
  - Datoteke: `frontend/index.html`
  - Končano, ko: med `<h2>Objavljeni oglasi</h2>` in tabelo je `<form class="filters" id="filters">` s poljema za temo
    (»Vse teme« + teme iz `GET /listings/themes`, izbira se ohrani, če je tema še na voljo) in stanje (»Vsa«, zapečaten,
    nov, rabljen), poljema za najnižjo in najvišjo ceno (`type="number" min="0.01" step="0.01"`) ter gumboma
    »Filtriraj« in »Počisti filtre«; teme se naložijo ob nalaganju strani in v `load()`.
- [ ] **T6** – Filtriranje, preverjanje cen in čiščenje filtrov
  - Datoteke: `frontend/index.html`
  - Končano, ko: »Filtriraj« preveri ceni (»Cena mora biti število, večje od 0.«, »Najnižja cena ne sme biti višja od
    najvišje.« – toast z napako, brez klica API), nastavi `filters` in pokliče `load()`, ki pošlje samo izpolnjene
    parametre (`URLSearchParams`); napaka backenda se prikaže z `errorText(data, "Filtri niso veljavni.")`;
    »Počisti filtre« izprazni polja, nastavi `filters = {}` in naloži vse oglase; prazen filtriran seznam prikaže
    »Noben oglas ne ustreza izbranim filtrom.«, prazen nefiltriran ostane »Ni objavljenih oglasov.«; rezervacija znova
    naloži seznam z istimi filtri; `npm run lint` je uspešen.
- [ ] **T7** – Testi Vitest za začetno stran
  - Datoteke: `tests/frontend/oglasi.test.js` (nova; uporabi `naloziStran` iz `stran.js`)
  - Končano, ko: osem testov iz plan.md (SK-1–SK-6, SK-8) obstaja in `npm test` je zelen.
- [ ] **T8** – Posodobitev dokumentacije
  - Datoteke: `docs/05-uporabniske-zgodbe.md` (US-17 in vrstica v »Pregled«), `docs/06-wireframes.md` (besedilo WF-01,
    slika ostane nespremenjena), `docs/04-arhitektura-in-tehnoloski-sklad.md` (primer `GET /listings?…`)
  - Končano, ko: US-17 vsebuje zgodbo, vlogo, povezavo na spec.md in vseh osem sprejemnih kriterijev; opis WF-01 omenja
    obrazec s filtri nad seznamom.

Nobena naloga ne spreminja zaščitenih datotek, zato ni nalog **[potrditev]**.

Po vsaki zaključeni nalogi kratek commit (`feat: …`, `test: …`, `docs: …`).

## Končno preverjanje

- [ ] `ruff check . && npm run lint && pytest && npm test` je uspešen
- [ ] Vsi sprejemni kriteriji iz spec.md so v plan.md pokriti s testom ali ročnim preverjanjem
- [ ] Ročno preverjanje v brskalniku: filtriranje po vsakem polju in kombinaciji, neveljavne cene, »Počisti filtre«,
      rezervacija s filtriranega seznama (kot kupec) in prikaz filtrov neprijavljenemu obiskovalcu
