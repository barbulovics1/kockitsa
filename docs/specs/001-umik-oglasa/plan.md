# Načrt: Umik oglasa

Specifikacija: [spec.md](spec.md)

## Povzetek

Oglas dobi nov status `withdrawn` (»umaknjen«). Prodajalec ga nastavi z novo končno točko
`POST /listings/{listing_id}/withdraw`, ki je dovoljena samo lastniku oglasa in samo iz statusov `pending` ali
`approved`. Na strani »Moji oglasi« se pri teh oglasih prikaže gumb »Umakni oglas« s potrditvenim oknom.
Obstoječe poizvedbe za javne oglase, oglase v pregledu in ujemanja že filtrirajo po statusu, zato jih ni treba spreminjati.

## Spremembe po delih

### Podatkovna baza

Sprememba `db/schema.sql` (zaščitena datoteka – **potrebna potrditev**): v omejitev `CHECK` stolpca `listings.status`
se doda vrednost `'withdrawn'`:

```sql
CHECK (status IN ('pending', 'approved', 'rejected', 'reserved', 'sold', 'withdrawn'))
```

Drugih sprememb ni (stolpec za čas umika ni zahtevan).

Na obstoječih bazah (produkcija na Neonu po združitvi v `main`, lokalna razvojna baza) je treba omejitev zamenjati
ročno; privzeto ime omejitve je `listings_status_check`:

```sql
ALTER TABLE listings DROP CONSTRAINT listings_status_check;
ALTER TABLE listings ADD CONSTRAINT listings_status_check
    CHECK (status IN ('pending', 'approved', 'rejected', 'reserved', 'sold', 'withdrawn'));
```

Lokalno je ta ukaz boljši od `docker compose down -v` (ki je za agenta prepovedan in pobriše podatke). Testna baza se
ustvari iz `schema.sql` pred vsakim testom, zato ne potrebuje ročnega posega.

### Backend

Nova končna točka v `backend/main.py` (po vzoru `release`):

| | |
|---|---|
| Metoda in pot | `POST /listings/{listing_id}/withdraw` |
| Vloga | `seller` (`user(request, "seller")`) |
| Pogoj | `seller_id` je prijavljeni prodajalec, `status IN ('pending', 'approved')` |
| SQL | `UPDATE listings SET status = 'withdrawn' WHERE id = %s AND seller_id = %s AND status IN ('pending', 'approved')` prek `change()` – atomaren prehod |
| Odgovor | 200 brez telesa |

Statusne kode:

- **401** – neprijavljen;
- **403** – kupec ali administrator (napačna vloga, »Dejanje ni dovoljeno za vašo vlogo«);
- **409** – oglas ne obstaja, pripada drugemu prodajalcu ali ima status `reserved`, `sold`, `rejected` ali `withdrawn`;
  sporočilo »Oglas ne obstaja ali dejanje ni dovoljeno« (iz `change()`, kot zahteva SK-7).

Tuj oglas drugega prodajalca vrne 409, ne 403 – enako kot obstoječi `sell` in `release`, tako da odgovor ne razkrije,
ali oglas obstaja.

Obstoječih končnih točk ni treba spreminjati:

- `GET /listings` filtrira `status = 'approved'`, `GET /admin/listings` `status = 'pending'`, `MATCHES` `l.status = 'approved'` → umaknjen oglas se ne prikaže (SK-4);
- `approve`/`reject` zahtevata `pending`, `reserve` `approved`, `sell`/`release` `reserved` → umaknjen oglas vrne 409 (SK-6);
- `GET /my/listings` vrne oglase ne glede na status (SK-5).

### Frontend

- `frontend/app.js`: v `STATUSES` dodaj `withdrawn: "umaknjen"`.
- `frontend/style.css`: barva značke `.withdrawn` – nevtralna, siva (na osnovi `var(--muted)`), ker gre za zaključen
  status brez napake.
- `frontend/moji-oglasi.html` (stolpec z dejanji):
  - pri statusih `pending` in `approved` gumb »Umakni oglas« (`btn ghost small`); pri `reserved` ostaneta obstoječa
    gumba; pri `rejected`, `sold` in `withdrawn` ni gumbov;
  - klik odpre `confirm("Ali res želite umakniti oglas?")`; če prodajalec ne potrdi, se zahtevek ne pošlje;
  - po potrditvi se pokliče obstoječa `act(`/listings/${l.id}/withdraw`, "Oglas je umaknjen.")`, ki prikaže
    `toast()` in znova naloži seznam (oglas ostane s statusom »umaknjen«).

Uporabi se vgrajeni `window.confirm` (brez knjižnic, ADR-0002); lasten modalni dialog ni potreben.

### Dokumentacija

- `docs/02-funkcionalnosti-in-obseg.md`: opis funkcionalnosti 11 (»izbriše« → status »umaknjen«), diagram življenjskega
  cikla (`v_pregledu --> umaknjen`, `objavljen --> umaknjen`, `umaknjen --> [*]`), pravilo »Umik oglasa ni status:
  oglas se izbriše …« zamenja pravilo iz SK-6/SK-7 (umik iz »v pregledu« ali »objavljen«, ni ga mogoče razveljaviti;
  zavrnjenega oglasa ni mogoče umakniti).
- `docs/03-podatkovni-model.md`: v tabelo vrednosti `status` doda `withdrawn` – umaknjen.
- `docs/05-uporabniske-zgodbe.md`: nova zgodba **US-16 – Umik oglasa** s sprejemnimi kriteriji iz spec.md.
- `docs/adr/0009-pravila-delovnega-procesa-v-backendu.md`: v kontekstu dopolni seznam statusov z `withdrawn`
  (manjša dopolnitev, odločitev se ne spremeni).

## Testi

**pytest – `tests/test_oglasi.py`:**

- `test_prodajalec_umakne_oglas_v_pregledu` – `pending` → 200, v `/my/listings` status `withdrawn`.
- `test_prodajalec_umakne_objavljen_oglas` – `approved` → 200, oglas ni več v `GET /listings`.
- `test_umaknjen_oglas_ni_med_oglasi_v_pregledu` – umaknjen `pending` oglas ni v `GET /admin/listings`.
- `test_umaknjen_oglas_ni_med_ujemajocimi_oglasi` – kupec s shranjenim iskanjem: oglas izgine iz `matches` in števec `/my/searches/count` je 0 (lahko v `tests/test_iskanja.py`).
- `test_umaknjenega_oglasa_ni_mogoce_odobriti_rezervirati_ali_znova_umakniti` – `approve`, `reserve`, `withdraw` → 409.
- `test_rezerviranega_prodanega_ali_zavrnjenega_oglasa_ni_mogoce_umakniti` – 409 s sporočilom »Oglas ne obstaja ali dejanje ni dovoljeno«, status se ne spremeni (parametrizirano po statusih).
- `test_oglas_lahko_umakne_samo_lastnik` – drug prodajalec → 409, kupec → 403, administrator → 403, neprijavljen → 401; status ostane `approved`.

**Vitest – `tests/frontend/moji-oglasi.test.js` (nova datoteka):**

Obstoječi testi uvozijo samo `app.js`; koda strani je v `<script>` v HTML. Test naloži `moji-oglasi.html`,
v globalnem obsegu izvede `app.js` in vgrajeni skript strani (npr. prek `new Function(...)`), `fetch` in
`window.confirm` pa nadomesti z `vi.fn()`.

- `gumb_umakni_je_samo_pri_oglasih_v_pregledu_in_objavljenih` – za vseh šest statusov preveri prisotnost gumba.
- `umaknjen_oglas_ima_znacko_umaknjen_in_nima_gumbov`.
- `brez_potrditve_se_zahtevek_ne_poslje` – `confirm` vrne `false` → ni klica `POST …/withdraw`.
- `po_potrditvi_se_oglas_umakne_in_prikaze_sporocilo` – `confirm` vrne `true` → `POST /listings/{id}/withdraw`, toast »Oglas je umaknjen.«

## Sledljivost

| Sprejemni kriterij | Kje je pokrit | Test |
|---|---|---|
| SK-1 gumb samo pri »v pregledu«/»objavljen« | `moji-oglasi.html` | Vitest `gumb_umakni_je_samo_pri_oglasih_v_pregledu_in_objavljenih` |
| SK-2 potrditveno okno, brez potrditve ni spremembe | `moji-oglasi.html` (`confirm`) | Vitest `brez_potrditve_se_zahtevek_ne_poslje` |
| SK-3 status »umaknjen« in sporočilo | `POST /listings/{id}/withdraw`, `STATUSES`, `act()` | pytest `test_prodajalec_umakne_oglas_v_pregledu`, `test_prodajalec_umakne_objavljen_oglas`; Vitest `po_potrditvi_se_oglas_umakne_in_prikaze_sporocilo` |
| SK-4 ni na javnem seznamu, pri administratorju, med ujemanji | obstoječi filtri po statusu v `GET /listings`, `GET /admin/listings`, `MATCHES` | pytest `test_prodajalec_umakne_objavljen_oglas`, `test_umaknjen_oglas_ni_med_oglasi_v_pregledu`, `test_umaknjen_oglas_ni_med_ujemajocimi_oglasi` |
| SK-5 viden v »Moji oglasi« brez gumbov | `GET /my/listings`, `moji-oglasi.html`, `.withdrawn` v `style.css` | pytest `test_prodajalec_umakne_oglas_v_pregledu`; Vitest `umaknjen_oglas_ima_znacko_umaknjen_in_nima_gumbov` |
| SK-6 ni razveljavitve, odobritve, rezervacije, ponovnega umika | pogoji `status = …` v obstoječih točkah in `withdraw` | pytest `test_umaknjenega_oglasa_ni_mogoce_odobriti_rezervirati_ali_znova_umakniti` |
| SK-7 rezerviran/prodan/zavrnjen → zavrnjeno s sporočilom | `status IN ('pending', 'approved')`, `change()` | pytest `test_rezerviranega_prodanega_ali_zavrnjenega_oglasa_ni_mogoce_umakniti` |
| SK-8 samo lastnik | `user(request, "seller")`, `seller_id = %s` | pytest `test_oglas_lahko_umakne_samo_lastnik` |

## Tveganja in odprta vprašanja

1. **Sprememba `db/schema.sql`** – zaščitena datoteka; potrebna je tvoja potrditev ter po združitvi ročni `ALTER TABLE`
   na Neonu (pred ali takoj ob namestitvi, sicer umik v produkciji vrne napako 500 zaradi omejitve `CHECK`).
   Lokalno predlagam isti `ALTER TABLE` namesto `docker compose down -v`.
2. **Neskladje z obstoječo dokumentacijo** – `docs/02-funkcionalnosti-in-obseg.md` pravi, da »umik oglasa ni status:
   oglas se izbriše« in da je umik mogoč, »dokler oglas ni rezerviran ali prodan« (torej tudi pri zavrnjenem).
   spec.md določa status »umaknjen«, brisanje postavlja izven obsega in umik zavrnjenega oglasa prepoveduje.
   Načrt sledi spec.md in posodobi dokumentacijo – potrdi, da je to namen.
3. **Tuj oglas → 409 namesto 403.** AGENTS.md predvideva 403 za »lasten oglas«; za tuj oglas pri `sell`/`release`
   koda vrača 409. Predlagam enako (409) zaradi doslednosti; če želiš 403, je potrebna dodatna poizvedba.
4. **Vitest za kodo strani** – prvi test, ki izvaja vgrajeni skript strani. Če ti pristop z `new Function` ni všeč,
   je alternativa premik logike gumbov v funkcijo v `app.js`, kar pa odstopa od konvencije »koda strani je v njeni datoteki HTML«.
5. **Ime statusa v kodi:** `withdrawn` (angleško, kot ostali statusi).

### Odločitve po pregledu

1. **Sprememba `db/schema.sql` je potrjena.** Lokalna razvojna baza se posodobi z `ALTER TABLE` iz tega načrta prek
   `docker compose exec db psql …`, ne z `docker compose down -v`. Produkcijsko bazo na Neonu po združitvi posodobi uporabnik.
2. **Velja spec.md.** `docs/02-funkcionalnosti-in-obseg.md` se popravi (umik je status »umaknjen«, ne izbris;
   zavrnjenega oglasa ni mogoče umakniti).
3. **Tuj oglas vrne 409**, kot `sell` in `release`. V `AGENTS.md` se pod »Statusne kode« pojasni: 403 pomeni napačno
   vlogo ali lasten oglas pri rezervaciji, tuj ali neobstoječ oglas pa vrne 409, da odgovor ne razkrije obstoja oglasa.
   Sprememba `AGENTS.md` se pred zapisom pokaže uporabniku.
4. **Test strani z `new Function` je sprejet.** Pomožna funkcija je splošna (naloži katerokoli stran iz `frontend/`)
   in je v ločeni datoteki v `tests/frontend/`. Postopek je kratko opisan v `.claude/skills/pisanje-testov/SKILL.md`.
