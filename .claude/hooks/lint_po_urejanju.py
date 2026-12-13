"""Hook PostToolUse: po urejanju datoteke .py ali .js na njej zažene linter s samodejnimi popravki.

Claude Code na standardni vhod pošlje JSON z opisom orodja. Če po popravkih ostanejo napake,
jih izpišemo na stderr in vrnemo izhodno kodo 2, da jih agent dobi kot povratno informacijo.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

projekt = Path(os.environ.get("CLAUDE_PROJECT_DIR", ".")).resolve()
podatki = json.load(sys.stdin)
pot = podatki.get("tool_input", {}).get("file_path")
if not pot:
    sys.exit(0)

datoteka = Path(pot).resolve()
if not datoteka.exists() or projekt not in datoteka.parents:
    sys.exit(0)
relativna = datoteka.relative_to(projekt)

if datoteka.suffix == ".py":
    ruff = projekt / ".venv" / "bin" / "ruff"
    ukaz = [str(ruff) if ruff.exists() else "ruff", "check", "--fix", str(relativna)]
elif datoteka.suffix == ".js" and relativna.parts[0] == "frontend":
    ukaz = ["npx", "--no-install", "eslint", "--fix", str(relativna)]
else:
    sys.exit(0)

try:
    # Ukaz je seznam s fiksnim programom (ruff/eslint), brez shell=True, zato vrivanje ukazov ni mogoče
    # nosemgrep
    rezultat = subprocess.run(ukaz, cwd=projekt, capture_output=True, text=True, timeout=60)
except FileNotFoundError:
    print(f"Linter ni nameščen: {ukaz[0]}. Glej ukaze za namestitev v AGENTS.md.", file=sys.stderr)
    sys.exit(2)

if rezultat.returncode != 0:
    print(f"Linter je v {relativna} našel napake, ki jih je treba popraviti:", file=sys.stderr)
    print(rezultat.stdout + rezultat.stderr, file=sys.stderr)
    sys.exit(2)