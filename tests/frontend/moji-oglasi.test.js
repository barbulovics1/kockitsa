import { afterEach, describe, expect, test, vi } from "vitest";
import { naloziStran } from "./stran.js";

const PRODAJALEC = { "/me": [200, { name: "Miha", role: "seller" }] };

const oglas = (id, status) => ({
    id, status, set_number: "10497-1", set_name: "Galaxy Explorer", condition: "new", price: "50.00",
    rejection_reason: null, created_at: "2026-12-01T10:00:00Z", buyer_name: null, buyer_email: null,
});

const vrstice = () => [...document.querySelectorAll("#mine tr")];
const gumbi = (vrstica) => [...vrstica.querySelectorAll("button")].map((b) => b.textContent);

afterEach(() => vi.unstubAllGlobals());

describe("moji oglasi – umik oglasa", () => {
    test("gumb Umakni oglas je samo pri oglasih v pregledu in objavljenih", async () => {
        const statusi = ["pending", "approved", "rejected", "reserved", "sold", "withdrawn"];
        naloziStran("moji-oglasi.html", { ...PRODAJALEC, "/my/listings": [200, statusi.map((s, i) => oglas(i + 1, s))] });
        await vi.waitFor(() => expect(vrstice()).toHaveLength(6));
        const zUmikom = vrstice().map((v, i) => [statusi[i], gumbi(v).includes("Umakni oglas")]);
        expect(Object.fromEntries(zUmikom)).toEqual({
            pending: true, approved: true, rejected: false, reserved: false, sold: false, withdrawn: false,
        });
    });

    test("umaknjen oglas ima značko umaknjen in nima gumbov", async () => {
        naloziStran("moji-oglasi.html", { ...PRODAJALEC, "/my/listings": [200, [oglas(1, "withdrawn")]] });
        await vi.waitFor(() => expect(vrstice()).toHaveLength(1));
        const znacka = document.querySelector("#mine .badge");
        expect(znacka.textContent).toBe("umaknjen");
        expect(znacka.classList).toContain("withdrawn");
        expect(gumbi(vrstice()[0])).toEqual([]);
    });

    test("brez potrditve se zahtevek za umik ne pošlje", async () => {
        vi.stubGlobal("confirm", vi.fn(() => false));
        const fetch = naloziStran("moji-oglasi.html", { ...PRODAJALEC, "/my/listings": [200, [oglas(7, "approved")]] });
        await vi.waitFor(() => expect(vrstice()).toHaveLength(1));
        document.querySelector("#mine button").click();
        expect(confirm).toHaveBeenCalledWith("Ali res želite umakniti oglas?");
        expect(fetch.mock.calls.some(([url]) => url === "/listings/7/withdraw")).toBe(false);
    });

    test("po potrditvi se oglas umakne in prikaže se sporočilo", async () => {
        vi.stubGlobal("confirm", vi.fn(() => true));
        const fetch = naloziStran("moji-oglasi.html", {
            ...PRODAJALEC,
            "/my/listings": [200, [oglas(7, "pending")]],
            "POST /listings/7/withdraw": [200, null],
        });
        await vi.waitFor(() => expect(vrstice()).toHaveLength(1));
        document.querySelector("#mine button").click();
        await vi.waitFor(() => expect(document.getElementById("toast").hidden).toBe(false));
        expect(fetch).toHaveBeenCalledWith("/listings/7/withdraw", expect.objectContaining({ method: "POST" }));
        expect(document.getElementById("toast").textContent).toBe("Oglas je umaknjen.");
        expect(document.getElementById("toast").className).toBe("");
    });
});
