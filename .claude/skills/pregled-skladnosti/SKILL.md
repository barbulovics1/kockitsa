---
name: pregled-skladnosti
description: Pregled združenega PR-ja glede skladnosti s specifikacijo (docs/specs) in arhitekturnimi odločitvami (docs/adr). Uporabi, ko uporabnik želi preveriti, ali PR ustreza specifikaciji ali ADR-jem.
---

# Pregled skladnosti PR-ja s specifikacijo in ADR-ji

Cilj: za podani združeni PR ugotovi, ali koda ustreza zahtevam iz specifikacije in odločitvam iz ADR-jev, ter pripravi poročilo z odstopanji in predlogi popravkov.

Pregled je **samo za branje**: ne spreminjaj kode, ne ustvarjaj commitov in ne objavljaj komentarjev, razen če uporabnik to izrecno zahteva.

## Vhod

- Številka PR-ja (npr. `#10`). Če je ni, vprašaj uporabnika.

## Koraki

1. **Pridobi PR.** Prek GitHub MCP (orodja za pull requeste) ali z `gh`:
   - `gh pr view <št> --json title,body,headRefName,mergeCommit,files`
   - `gh pr diff <št>`
   Preveri, da je PR združen (merged). Če ni, to navedi v poročilu.

2. **Poišči specifikacijo.** Iz naslova, opisa, imena veje in spremenjenih datotek ugotovi, na katero mapo v `docs/specs/` se PR nanaša (npr. `002-filtriranje-oglasov`). Preberi `spec.md`, `plan.md` in `tasks.md`.
   Če specifikacije ni, to navedi in preveri samo ADR-je.

3. **Izpiši zahteve.** Iz `spec.md` naštej vse preverljive zahteve (funkcionalne zahteve, sprejemni kriteriji, robni primeri) in jim daj oznake (Z1, Z2, …). Iz `tasks.md` preveri, ali so vse naloge označene kot opravljene.

4. **Preberi ADR-je.** Preberi vse `docs/adr/0*.md` (ne predloge `adr-template.md`). ADR-ji so v obliki MADR: pravilo za kodo je v razdelku »Odločitev«, njegove omejitve pa v »Posledice«. Za vsak ADR določi, ali se nanaša na spremenjeno kodo.
   Primeri, kaj preveriti:
   - 0001, 0002: frontend je ločen, brez ogrodja, z backendom govori le prek REST API.
   - 0003, 0004: backend je FastAPI, poizvedbe so surovi SQL s parametri `%s`, brez ORM in brez sestavljanja SQL iz uporabniškega vnosa.
   - 0005, 0006: PostgreSQL, sprememba sheme je v `db/`.
   - 0007, 0008: seja v podpisanem piškotku, gesla z bcrypt, ena aktivna vloga na račun.
   - 0009: pravila delovnega procesa (stanja oglasov, dovoljenja) so v backendu, ne samo v frontendu.
   - 0010: katalog kompletov iz Brickset API.

5. **Primerjaj kodo.** Za vsako zahtevo in vsak relevanten ADR poišči kodo v diffu (in po potrebi v trenutni kodi repozitorija) ter določi oceno:
   - **Skladno**: zahteva je izpolnjena, navedi dokaz (datoteka:vrstica ali test).
   - **Odstopanje**: koda ne ustreza zahtevi ali ADR-ju.
   - **Ni mogoče presoditi**: zahteva je nejasna, preverljiva samo ročno (npr. videz, uporabniška izkušnja) ali manjka informacija. Vedno navedi razlog.
   Ne ugibaj: brez dokaza v kodi ocena ni »Skladno«.

6. **Preveri teste.** Ali za zahteve obstajajo testi (`tests/`, `tests/frontend/`, `e2e/`)? Zahteva brez testa ni samodejno odstopanje, a to omeni.

## Izhod

Poročilo v slovenščini, v tej obliki:

```markdown
## Pregled skladnosti PR #<št>: <naslov>

**Specifikacija:** docs/specs/<mapa>/ | **Pregledani ADR-ji:** <seznam>

### Povzetek
<2–4 stavki: splošna ocena, število skladnih zahtev, odstopanj in nepresojenih>

### Zahteve iz specifikacije
| Oznaka | Zahteva | Ocena | Dokaz |
|---|---|---|---|
| Z1 | ... | Skladno / Odstopanje / Ni mogoče presoditi | datoteka:vrstica |

### Skladnost z ADR-ji
| ADR | Ocena | Dokaz |
|---|---|---|

### Odstopanja
Za vsako odstopanje:
- **Lokacija:** `pot/do/datoteke.py:vrstica`
- **Zahteva / ADR:** Z3 ali ADR 0004 (kratek citat)
- **Opis:** kaj je narobe
- **Predlagan popravek:** konkretna sprememba

Če odstopanj ni, napiši »Ni odstopanj.«

### Ni mogoče presoditi
- <zahteva> – <razlog>
```
