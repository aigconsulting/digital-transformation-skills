#!/usr/bin/env python3
"""Copia scripts/digital_common.py in ogni <skill>/scripts/ oppure controlla che le copie coincidano.

Uso (dalla radice del repo):
  python3 scripts/sync_common.py          aggiorna le copie
  python3 scripts/sync_common.py --check  controlla (usato dalla CI); esce con 1 se una copia manca o differisce
Ogni validatore importa la copia nella propria cartella, così funziona anche da una copia isolata della skill.
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = ROOT / "scripts" / "digital_common.py"


def skills():
    return sorted(p.parent for p in ROOT.glob("*/SKILL.md"))


def main(argv):
    check = "--check" in argv[1:]
    src = SOURCE.read_bytes()
    bad = []
    for sk in skills():
        dst = sk / "scripts" / "digital_common.py"
        if check:
            if not dst.is_file() or dst.read_bytes() != src:
                bad.append(str(dst.relative_to(ROOT)))
        else:
            dst.parent.mkdir(exist_ok=True)
            dst.write_bytes(src)
    if bad:
        print("Copie di digital_common.py mancanti o diverse da scripts/digital_common.py: " + ", ".join(bad))
        print("Eseguire: python3 scripts/sync_common.py")
        return 1
    print(("Copie coincidenti: " if check else "Copie aggiornate: ") + str(len(skills())))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
