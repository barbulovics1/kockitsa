# 002 – Filtriranje oglasov

## Uporabniška zgodba

> **Kot** obiskovalec **želim** objavljene oglase filtrirati po temi kompleta, stanju in ceni, **da** hitro najdem komplete, ki me zanimajo, in mi ni treba pregledovati celotnega seznama.

- **Uporabniška vloga:** vsi obiskovalci (neprijavljeni, kupec, prodajalec)
- **Povezana funkcionalnost:** 10 – Filtriranje oglasov

## Sprejemni kriteriji

1. **SK-1** Nad seznamom »Objavljeni oglasi« je obrazec s filtri: tema (izbira), stanje (izbira: vsa, zapečaten, nov, rabljen), najnižja cena in najvišja cena ter gumba »Filtriraj« in »Počisti filtre«.
2. **SK-2** Izbira teme ponuja samo teme, za katere obstaja vsaj en objavljen oglas, razvrščene po abecedi, in možnost »Vse teme«.
3. **SK-3** Po kliku na »Filtriraj« seznam prikaže samo objavljene oglase, ki ustrezajo vsem izpolnjenim filtrom hkrati; prazni filtri ne omejujejo seznama. Meji cene sta vključni.
4. **SK-4** Če nobeden oglas ne ustreza filtrom, se prikaže sporočilo »Noben oglas ne ustreza izbranim filtrom.«
5. **SK-5** Gumb »Počisti filtre« izprazni vsa polja in znova prikaže vse objavljene oglase.
6. **SK-6** Cena mora biti število, večje od 0; če je najnižja cena višja od najvišje, se seznam ne filtrira in prikaže se sporočilo »Najnižja cena ne sme biti višja od najvišje.«
7. **SK-7** Filtriranje izvede backend prek obstoječe končne točke za objavljene oglase, da ga lahko uporabljajo tudi drugi odjemalci (npr. MCP strežnik). Neveljavne vrednosti filtrov (neznano stanje, cena ≤ 0, najnižja cena višja od najvišje) backend zavrne.
8. **SK-8** Filtrirani seznam vsebuje samo oglase s statusom »objavljen«; gumb »Rezerviraj« za kupca deluje enako kot na nefiltriranem seznamu.

## Izven obsega

- Razvrščanje seznama (po ceni, datumu).
- Iskanje po imenu ali številki kompleta na tej strani.
- Ohranjanje filtrov v naslovu strani ali po osvežitvi.
- Izbira več tem ali več stanj hkrati.