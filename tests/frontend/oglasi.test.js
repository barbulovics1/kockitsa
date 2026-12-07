import { afterEach, describe, expect, test, vi } from "vitest";
import { naloziStran } from "./stran.js";

const NEPRIJAVLJEN = { "/me": [200, null], "/listings/themes": [200, ["Creator", "Icons"]] };
const KUPEC = { ...NEPRIJAVLJEN, "/me": [200, { name: "Ana", role: "buyer" }] };

const oglas = (id, condition = "new", price = "50.00") => ({
    id, set_number: "10497-1", set_name: "Galaxy Explorer", theme: "Icons", condition, price, seller_name: "Miha",
});

const polje = (ime) => document.querySelector(`#filters [name=${ime}]`);
const gumb = (besedilo) => [...document.querySelectorAll("button")].find((b) => b.textContent === besedilo);
const vrstice = () => [...document.querySelectorAll("#listings tr")];
const toast = () => document.getElementById("toast");
const klici = (fetch, zacetek) => fetch.mock.calls.map(([url]) => url).filter((url) => url.startsWith(zacetek));

async function nalozena(odgovori) {
    const fetch = naloziStran("index.html", { "/listings": [200, [oglas(1), oglas(2)]], ...odgovori });
    await vi.waitFor(() => expect(vrstice()).toHaveLength(2));
    await vi.waitFor(() => expect(polje("theme").options).toHaveLength(3));
    return fetch;
}

afterEach(() => vi.unstubAllGlobals());

describe("objavljeni oglasi – filtri", () => {
    test("obrazec s filtri je nad seznamom", async () => {
        await nalozena(NEPRIJAVLJEN);
        const obrazec = document.getElementById("filters");
        expect(obrazec.compareDocumentPosition(document.querySelector("table")) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
        expect(["theme", "condition", "min_price", "max_price"].every((ime) => polje(ime))).toBe(true);
        expect([...polje("condition").options].map((o) => o.textContent)).toEqual(["Vsa", "zapečaten", "nov", "rabljen"]);
        expect(gumb("Filtriraj")).toBeDefined();
        expect(gumb("Počisti filtre")).toBeDefined();
    });

    test("izbira teme ponuja vse teme in teme iz backenda", async () => {
        await nalozena(NEPRIJAVLJEN);
        const moznosti = [...polje("theme").options].map((o) => [o.value, o.textContent]);
        expect(moznosti).toEqual([["", "Vse teme"], ["Creator", "Creator"], ["Icons", "Icons"]]);
    });

    test("filtriraj pošlje samo izpolnjene filtre", async () => {
        const fetch = await nalozena({ ...NEPRIJAVLJEN, "/listings?condition=new&max_price=60": [200, [oglas(1)]] });
        polje("condition").value = "new";
        polje("max_price").value = "60";
        gumb("Filtriraj").click();
        await vi.waitFor(() => expect(vrstice()).toHaveLength(1));
        expect(klici(fetch, "/listings?")).toEqual(["/listings?condition=new&max_price=60"]);
    });

    test("prazen rezultat prikaže sporočilo", async () => {
        await nalozena({ ...NEPRIJAVLJEN, "/listings?theme=Creator": [200, []] });
        polje("theme").value = "Creator";
        gumb("Filtriraj").click();
        await vi.waitFor(() => expect(vrstice()[0].textContent).toBe("Noben oglas ne ustreza izbranim filtrom."));
        expect(vrstice()).toHaveLength(1);
    });

    test("najnižja cena višja od najvišje ne filtrira seznama", async () => {
        const fetch = await nalozena(NEPRIJAVLJEN);
        polje("min_price").value = "60";
        polje("max_price").value = "50";
        gumb("Filtriraj").click();
        expect(toast().hidden).toBe(false);
        expect(toast().textContent).toBe("Najnižja cena ne sme biti višja od najvišje.");
        expect(toast().className).toBe("error");
        expect(klici(fetch, "/listings?")).toEqual([]);
        expect(vrstice()).toHaveLength(2);
    });

    test("cena nič ni dovoljena", async () => {
        const fetch = await nalozena(NEPRIJAVLJEN);
        polje("min_price").value = "0";
        gumb("Filtriraj").click();
        expect(toast().textContent).toBe("Cena mora biti število, večje od 0.");
        expect(toast().className).toBe("error");
        expect(klici(fetch, "/listings?")).toEqual([]);
    });

    test("počisti filtre izprazni polja in naloži vse oglase", async () => {
        const fetch = await nalozena({ ...NEPRIJAVLJEN, "/listings?theme=Icons&condition=used": [200, [oglas(2, "used")]] });
        polje("theme").value = "Icons";
        polje("condition").value = "used";
        gumb("Filtriraj").click();
        await vi.waitFor(() => expect(vrstice()).toHaveLength(1));
        gumb("Počisti filtre").click();
        await vi.waitFor(() => expect(vrstice()).toHaveLength(2));
        expect(["theme", "condition", "min_price", "max_price"].map((ime) => polje(ime).value)).toEqual(["", "", "", ""]);
        expect(klici(fetch, "/listings").filter((url) => url !== "/listings/themes").at(-1)).toBe("/listings");
    });

    test("rezervacija ohrani filtre", async () => {
        const filtrirano = "/listings?condition=used";
        const fetch = await nalozena({
            ...KUPEC,
            [filtrirano]: [200, [oglas(2, "used")]],
            "POST /listings/2/reserve": [200, { ...oglas(2, "used"), seller_email: "miha@test.si" }],
        });
        polje("condition").value = "used";
        gumb("Filtriraj").click();
        await vi.waitFor(() => expect(vrstice()).toHaveLength(1));
        gumb("Rezerviraj").click();
        await vi.waitFor(() => expect(klici(fetch, filtrirano)).toHaveLength(2));
        expect(fetch).toHaveBeenCalledWith("/listings/2/reserve", expect.objectContaining({ method: "POST" }));
        expect(toast().textContent).toBe("Oglas je rezerviran.");
    });
});
