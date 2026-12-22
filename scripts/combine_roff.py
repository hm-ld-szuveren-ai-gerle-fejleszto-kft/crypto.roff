#!/usr/bin/env python3
# :3 includes are expanded before groff sees UTF-8.
# Expand includes recursively so included UTF-8 bytes are not re-converted.
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
INCLUDE = re.compile(r"^\.so\s+(\S+)\s*$", re.MULTILINE)
OUTPUT = ROOT / "build" / "book-combined.roff"


def expand(path: Path, stack: tuple[Path, ...] = ()) -> str:
    path = path.resolve()
    if path in stack:
        raise RuntimeError(f"recursive roff include: {path}")
    text = path.read_text(encoding="utf-8")

    def replace(match: re.Match) -> str:
        name = match.group(1)
        candidate = path.parent / name
        if not candidate.exists():
            candidate = ROOT / name
        if not candidate.is_file():
            raise FileNotFoundError(f"include not found: {name} (from {path})")
        return expand(candidate, stack + (path,))

    return INCLUDE.sub(replace, text)


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(expand(ROOT / "report.roff"), encoding="utf-8")
    print(f"wrote {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(1)
