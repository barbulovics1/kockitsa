# Načrt: Filtriranje oglasov

Specifikacija: [spec.md](spec.md)

## Povzetek

Obstoječa končna točka `GET /listings` dobi neobvezne parametre poizvedbe `theme`, `condition`, `min_price` in
`max_price`, ki jih backend preveri in uporabi v istem `SELECT` (vsi izpolnjeni filtri hkrati, meji cene vključni).
Nova končna točka `GET /listings/themes` vrne abecedni seznam tem, za katere obstaja vsaj en objavljen oglas.
Na začetni strani (`frontend/index.html`) se nad tabelo »Objavljeni oglasi« doda obrazec s filtri ter gumboma
»Filtriraj« in »Počisti filtre«. Shema baze se ne spremeni.

## Spremembe po delih

### Podatkovna baza

Brez sprememb. Filtri uporabljajo obstoječe stolpce `sets.theme`, `listings.condition` in `listings.price`.
Indeksi niso potrebni (majhna količina podatkov).

### Backend

**Sprememba `GET /listings`** (`approved_listings` v `backend/main.py`):

| | |
|---|---|
| Vloga | brez prijave (kot doslej) |
| Parametri | `theme: str \| None`, `condition: Literal["sealed", "new", "used"] \| None`, `min_price: Decimal \| None = Query(None, gt=0, max_digits=10, decimal_places=2)`, `max_price` enako |
| Brez parametrov | vrne vse objavljene oglase – obstoječe vedenje se ne spremeni |
| Odgovor | isti stolpci kot doslej, `ORDER BY l.created_at DESC` |

SQL ostane en statičen niz brez f-stringov; neizpolnjen filter se izključi s pogojem `IS NULL` nad parametrom:

```sql
SELECT l.id, s.set_number, s.name AS set_name, s.theme, l.condition, l.price, u.name AS seller_name
FROM listings l
JOIN sets s ON s.id = l.set_id
JOIN users u ON u.id = l.seller_id
WHERE l.status = 'approved'
AND (%s::text IS NULL OR s.theme = %s)
AND (%s::text IS NULL OR l.condition = %s)
AND (%s::numeric IS NULL OR l.price >= %s)
AND (%s::numeric IS NULL OR l.price <= %s)
ORDER BY l.created_at DESC
```

(vsak parameter se v `params` poda dvakrat; eksplicitni `::text`/`::numeric` sta potrebna, ker psycopg pri `None`
ne pozna tipa). Pogoj `l.status = 'approved'` ostane nespremenjen, zato filtrirani seznam vsebuje samo objavljene oglase (SK-8).

Statusne kode:

- **200** – seznam (lahko prazen);
- **422** – neznano stanje, cena ni število ali je ≤ 0, več kot dve decimalki (Pydantic/FastAPI);
- **422** – `min_price > max_price`: ročno `HTTPException(422, "Najnižja cena ne sme biti višja od najvišje.")`,
  da je sporočilo slovensko in prikazljivo (Pydantic vrne seznam napak, ki ga `errorText()` ne prikaže).

Prazen niz pri `theme` (`?theme=`) se obravnava kot neizpolnjen filter (`theme or None`); frontend praznih parametrov
sicer ne pošilja.

**Nova `GET /listings/themes`** – brez prijave:

```sql
SELECT DISTINCT s.theme
FROM listings l
JOIN sets s ON s.id = l.set_id
WHERE l.status = 'approved'
ORDER BY s.theme
```

Vrne seznam nizov, npr. `["Creator", "Icons"]`. Pot ne trči z obstoječimi `/listings/{listing_id}/…` (te so samo `POST`
in imajo dodaten segment). Ločena točka je boljša od izpeljave tem iz seznama na frontendu, ker se po filtriranju
seznam zmanjša, teme pa morajo ostati vse (SK-2), in ker jo lahko uporablja tudi drug odjemalec (npr. MCP).

### Frontend

`frontend/index.html` – v panelu »Objavljeni oglasi« med `<h2>` in tabelo obrazec `<form class="filters" id="filters">`:

- **Tema** – `<select name="theme">` z možnostjo »Vse teme« (prazna vrednost) in temami iz `GET /listings/themes`;
- **Stanje** – `<select name="condition">`: »Vsa« (prazna vrednost), zapečaten, nov, rabljen (oznake iz `CONDITIONS`);
- **Najnižja cena (€)** in **Najvišja cena (€)** – `<input type="number" min="0.01" step="0.01">`;
- gumb »Filtriraj« (`btn small`, `type="submit"`) in »Počisti filtre« (`btn ghost small`, `type="button"`).

Vidno vsem obiskovalcem (tudi neprijavljenim). Koda ostane v `<script>` strani:

- spremenljivka `filters` hrani **uveljavljene** filtre (privzeto `{}`); `load()` kliče
  `api("GET", "/listings" + poizvedba)`, kjer se poizvedba sestavi z `URLSearchParams` samo iz izpolnjenih polj;
- `loadThemes()` napolni izbiro tem; kliče se ob nalaganju strani in v `load()`, da po rezervaciji zadnjega oglasa
  teme izgine iz izbire; izbrana tema se ohrani, če je še na voljo;
- **»Filtriraj«** (`submit`, `preventDefault`): preveri ceni – izpolnjena cena mora biti > 0, sicer `toast("Cena mora
  biti število, večje od 0.", true)`; če je najnižja višja od najvišje, `toast("Najnižja cena ne sme biti višja od
  najvišje.", true)` in seznam se **ne** spremeni (ni klica API). Sicer nastavi `filters` in pokliče `load()`;
- napako backenda (422) prikaže z `toast(errorText(data, "Filtri niso veljavni."), true)`;
- **»Počisti filtre«**: `form.reset()`, `filters = {}`, `load()`;
- prazen seznam: pri aktivnih filtrih vrstica »Noben oglas ne ustreza izbranim filtrom.«, brez filtrov obstoječa
  »Ni objavljenih oglasov.«;
- `reserve()` že kliče `load()`, ki uporabi trenutne `filters`, zato rezervacija deluje enako in seznam ostane filtriran (SK-8).

`frontend/style.css` – razred `.filters`: vodoravna mreža (`display: flex; flex-wrap: wrap; gap; align-items: end`)
z oznakami kot pri `.form label`, da se na ozkem zaslonu polja prelomijo.

### Dokumentacija

- `docs/05-uporabniske-zgodbe.md`: nova zgodba **US-17 – Filtriranje oglasov** (funkcionalnost 10, vsi obiskovalci,
  povezava na spec.md) s sprejemnimi kriteriji iz spec.md; vrstica v tabeli »Pregled«.
- `docs/06-wireframes.md`: v opis WF-01 dodati obrazec s filtri nad seznamom (US-17).
- `docs/04-arhitektura-in-tehnoloski-sklad.md`: med primere dodati `GET /listings?theme=…&condition=…` (neobvezno).
- `docs/02-funkcionalnosti-in-obseg.md`: brez spremembe (opis funkcionalnosti 10 že ustreza).

## Testi

**pytest – nova datoteka `tests/test_filtri.py`** (pomožna funkcija ustvari in odobri več oglasov z različno temo,
stanjem in ceno; v katalogu sta `Icons` – komplet 1 in `Creator` – komplet 2):

- `test_brez_filtrov_so_prikazani_vsi_objavljeni_oglasi` – brez parametrov enak rezultat kot doslej.
- `test_filter_po_temi` – `?theme=Icons` vrne samo oglase kompleta 1.
- `test_filter_po_stanju` – `?condition=used` vrne samo rabljene.
- `test_meji_cene_sta_vkljucni` – oglasi po 20, 50, 80 €; `min_price=20&max_price=50` vrne 20 in 50.
- `test_vsi_filtri_hkrati` – kombinacija teme, stanja in cene vrne presek.
- `test_noben_oglas_ne_ustreza_filtrom` – 200 in prazen seznam.
- `test_filtrirani_seznam_vsebuje_samo_objavljene_oglase` – oglasi `pending`, `reserved`, `withdrawn`, ki ustrezajo
  filtrom, niso v odgovoru.
- `test_neveljavni_filtri_so_zavrnjeni` – parametrizirano: `condition=rabljen`, `min_price=0`, `max_price=-5`,
  `min_price=abc` → 422.
- `test_najnizja_cena_visja_od_najvisje_je_zavrnjena` – 422 s sporočilom »Najnižja cena ne sme biti višja od najvišje.«
- `test_teme_samo_objavljenih_oglasov_po_abecedi` – teme oglasov v pregledu niso vključene, vsaka tema enkrat,
  vrstni red `["Creator", "Icons"]`.
- `test_rezervacija_filtriranega_oglasa` – kupec rezervira oglas, najden s filtrom → 200, oglas ni več v filtriranem seznamu.

**Vitest – nova datoteka `tests/frontend/oglasi.test.js`** (s pomožno `naloziStran("index.html", …)` iz `stran.js`):

- `obrazec_s_filtri_je_nad_seznamom` – polja tema, stanje, najnižja/najvišja cena in oba gumba; izbira stanja ima
  »Vsa«, zapečaten, nov, rabljen.
- `izbira_teme_ponuja_vse_teme_in_teme_iz_backenda` – »Vse teme« + teme iz `GET /listings/themes` v podanem vrstnem redu.
- `filtriraj_poslje_samo_izpolnjene_filtre` – izpolnjeni stanje in najvišja cena → `GET /listings?condition=new&max_price=60`.
- `prazen_rezultat_prikaze_sporocilo` – »Noben oglas ne ustreza izbranim filtrom.«
- `najnizja_cena_visja_od_najvisje_ne_filtrira` – toast s sporočilom, ni klica `/listings?…`.
- `cena_nic_ni_dovoljena` – `0` v polju → toast z napako, ni klica.
- `pocisti_filtre_izprazni_polja_in_nalozi_vse_oglase` – polja prazna, zadnji klic `GET /listings` brez parametrov.
- `rezervacija_ohrani_filtre` – kupec filtrira, klikne »Rezerviraj« → `POST /listings/{id}/reserve`, nato ponovni
  `GET /listings` z istimi parametri.

## Sledljivost

| Sprejemni kriterij | Kje je pokrit | Test |
|---|---|---|
| SK-1 obrazec s filtri in gumboma | `index.html` (`#filters`), `.filters` v `style.css` | Vitest `obrazec_s_filtri_je_nad_seznamom` |
| SK-2 teme samo z objavljenimi oglasi, po abecedi, »Vse teme« | `GET /listings/themes`, `loadThemes()` | pytest `test_teme_samo_objavljenih_oglasov_po_abecedi`; Vitest `izbira_teme_ponuja_vse_teme_in_teme_iz_backenda` |
| SK-3 vsi filtri hkrati, prazni ne omejujejo, vključni meji | parametri in `WHERE` v `GET /listings`, `URLSearchParams` samo izpolnjenih polj | pytest `test_brez_filtrov_…`, `test_filter_po_temi`, `test_filter_po_stanju`, `test_meji_cene_sta_vkljucni`, `test_vsi_filtri_hkrati`; Vitest `filtriraj_poslje_samo_izpolnjene_filtre` |
| SK-4 sporočilo ob praznem rezultatu | `load()` v `index.html` | pytest `test_noben_oglas_ne_ustreza_filtrom`; Vitest `prazen_rezultat_prikaze_sporocilo` |
| SK-5 »Počisti filtre« | `form.reset()`, `filters = {}`, `load()` | Vitest `pocisti_filtre_izprazni_polja_in_nalozi_vse_oglase` |
| SK-6 cena > 0, najnižja ≤ najvišja s sporočilom | preverjanje pred klicem v `index.html` | Vitest `najnizja_cena_visja_od_najvisje_ne_filtrira`, `cena_nic_ni_dovoljena` |
| SK-7 filtriranje v backendu, neveljavne vrednosti zavrnjene | `GET /listings` (Pydantic `Literal`, `gt=0`, ročni 422) | pytest `test_neveljavni_filtri_so_zavrnjeni`, `test_najnizja_cena_visja_od_najvisje_je_zavrnjena` |
| SK-8 samo objavljeni, rezervacija deluje enako | `l.status = 'approved'`, `reserve()` → `load()` s `filters` | pytest `test_filtrirani_seznam_vsebuje_samo_objavljene_oglase`, `test_rezervacija_filtriranega_oglasa`; Vitest `rezervacija_ohrani_filtre` |

## Tveganja in odprta vprašanja

1. **Nova končna točka `GET /listings/themes`.** SK-7 zahteva filtriranje prek obstoječe točke – to je izpolnjeno;
   za seznam tem predlagam ločeno točko (glej Backend). Alternativa brez nove točke: teme izpeljati na frontendu iz
   prvega nefiltriranega klica `GET /listings`, vendar je potem pri rezervaciji potreben dodaten nefiltriran klic.
2. **Statusna koda za `min_price > max_price`.** Predlagam 422 (»neveljavni podatki«) z ročnim `HTTPException`, ne
   validatorjem Pydantic, da je sporočilo slovensko in ga `errorText()` prikaže. Ostale napake (neznano stanje,
   cena ≤ 0) vrnejo privzeti 422 FastAPI s seznamom napak – frontend jih praviloma prepreči že sam.
3. **Besedilo napake za ceno ≤ 0** ni v spec.md; predlagam »Cena mora biti število, večje od 0.«
4. **Ujemanje teme** je natančno (`s.theme = %s`), ker vrednost izbere uporabnik s seznama; ni `ILIKE`.
5. **Kdaj se seznam osveži:** samo ob kliku na »Filtriraj« (kot v SK-3), ne ob vsaki spremembi polja.
6. **Slika `docs/wireframes/WF-01-objavljeni-oglasi.png`** filtrov ne prikazuje; posodobim samo besedilo v
   `06-wireframes.md`, sliko pa lahko po želji posodobiš ti.
7. **Številka zgodbe:** US-17 (zadnja je US-16).

### Odločitve po pregledu

1. **Teme vrne nova končna točka `GET /listings/themes`**, ker jo bo kasneje uporabljal tudi strežnik MCP.
2. **Najnižja cena višja od najvišje** vrne 422 z ročnim `HTTPException(422, "Najnižja cena ne sme biti višja od najvišje.")`.
3. **Sporočilo za ceno ≤ 0** je »Cena mora biti število, večje od 0.«
4. **Slika `docs/wireframes/WF-01-objavljeni-oglasi.png` se ne spreminja**; posodobi se samo besedilo v `docs/06-wireframes.md`.
