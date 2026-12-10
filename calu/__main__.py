"""CLI: `python -m calu validate`, `build [dist]`, `site [_site]` o `links [--report archivo]`."""
from __future__ import annotations

import sys
from pathlib import Path

from .data import ROOT, ValidationError, load_all
from .export import build


def main(argv: list[str]) -> int:
    cmd = argv[0] if argv else "validate"
    if cmd == "links":
        from .links import main as links_main
        return links_main(argv[1:])
    try:
        unis = load_all()
    except ValidationError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if cmd == "validate":
        n = sum(len(u.events) for u in unis)
        print(f"OK: {len(unis)} universidades, {n} eventos")
        return 0
    if cmd == "build":
        out = Path(argv[1]) if len(argv) > 1 else ROOT / "dist"
        for p in build(unis, out):
            print(p.relative_to(out))
        return 0
    if cmd == "site":
        from .site import build_site
        out = Path(argv[1]) if len(argv) > 1 else ROOT / "_site"
        files = build_site(out, unis)
        print(f"{len(files)} archivos en {out}")
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
