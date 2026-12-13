import js from "@eslint/js";
import globals from "globals";

// pogoste bližnjice pri razvoju z agenti: preskočeni ali izolirani testi
const IZOLIRANI_TESTI = ["test", "it", "describe"].flatMap((object) => [
    { object, property: "only", message: "Izoliran test (.only) preskoči vse ostale teste." },
    { object, property: "skip", message: "Preskočen test (.skip) ne preverja ničesar." },
]);

export default [
    js.configs.recommended,
    {
        rules: {
            // potencialne napake in vzdržljivost
            "no-empty": ["error", { allowEmptyCatch: false }],
            "no-unreachable": "error",
            "complexity": ["error", 15],
            "max-depth": ["error", 4],
            "no-restricted-properties": ["error", ...IZOLIRANI_TESTI],
        },
    },
    {
        files: ["frontend/**/*.js"],
        languageOptions: {
            ecmaVersion: 2022,
            sourceType: "script",
            globals: globals.browser,
        },
        rules: {
            // funkcije iz app.js uporabljajo strani HTML, zato preverjamo samo lokalne spremenljivke
            "no-unused-vars": ["error", { vars: "local" }],
        },
    },
    {
        files: ["tests/frontend/**/*.js", "vitest.config.js", "eslint.config.js"],
        languageOptions: {
            ecmaVersion: 2022,
            sourceType: "module",
            globals: { ...globals.browser, ...globals.node },
        },
    },
];