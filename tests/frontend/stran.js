import { readFileSync } from "node:fs";
import { vi } from "vitest";

// Naloži stran iz frontend/ in izvede njene skripte (app.js in vgrajeni <script>) v istem obsegu, kot v brskalniku.
// odgovori: { "/me": [200, {...}], "POST /listings/1/withdraw": [200, null] } – ključ je "METODA url" ali samo url.
// Neznan URL vrne 404. Vrne lažni fetch, da test preveri poslane zahtevke.
export function naloziStran(stran, odgovori = {}) {
    const html = readFileSync(`frontend/${stran}`, "utf8");
    const skripte = [...html.matchAll(/<script(?: src="([^"]+)")?>([\s\S]*?)<\/script>/g)]
        .map(([, src, koda]) => (src ? readFileSync(`frontend/${src}`, "utf8") : koda));
    document.documentElement.innerHTML = html.replace(/<script[\s\S]*?<\/script>/g, "");
    window.history.replaceState({}, "", `/${stran}`);
    const fetch = vi.fn(async (url, { method = "GET" } = {}) => {
        const [status, data] = odgovori[`${method} ${url}`] ?? odgovori[url] ?? [404, { detail: "Ni najdeno" }];
        return { ok: status < 400, json: async () => data };
    });
    vi.stubGlobal("fetch", fetch);
    new Function(skripte.join("\n"))();
    return fetch;
}
