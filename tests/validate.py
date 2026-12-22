#!/usr/bin/env python3
import argparse
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHAPTERS = [
    "00-front-matter", "01-number-theory", "02-algebra-probability",
    "03-threat-model", "04-hash-mac", "05-kdf-passwords",
    "06-symmetric", "07-diffie-hellman", "08-rsa", "09-ecc",
    "10-signatures-pki", "11-random-key-management", "12-protocols",
    "13-libressl-openssh", "14-libsodium", "15-fips-standards",
    "16-secure-implementation", "17-capstone", "18-references",
]
INSTRUCTIONAL = set(CHAPTERS[1:-1])
MIN_CHAPTER_BYTES = 24576
HEADINGS = (
    "Cél és előfeltételek", "Fogalmak", "Munkált példa",
    "Biztonsági határok", "Gyakorlatok", "Összefoglaló",
)
TERMS = {
    "01-number-theory": ["moduláris", "Euklidészi", "moduláris inverz"],
    "02-algebra-probability": ["csoport", "véges test", "valószínűség"],
    "04-hash-mac": ["SHA-256", "HMAC", "HKDF"],
    "05-kdf-passwords": ["Argon2id", "bcrypt", "scrypt", "PBKDF2"],
    "06-symmetric": ["AES", "AEAD", "nonce"],
    "07-diffie-hellman": ["Diffie", "diszkrét logaritmus"],
    "08-rsa": ["RSA", "OAEP", "PSS"],
    "09-ecc": ["elliptikus", "X25519", "Ed25519"],
    "13-libressl-openssh": ["LibreSSL", "OpenSSH"],
    "14-libsodium": ["libsodium"],
    "15-fips-standards": ["FIPS 140-3", "CMVP"],
}


def run(*args):
    return subprocess.run(
        args, cwd=ROOT, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def check_chapter_size(name, text):
    size = len(text.encode("utf-8"))
    check(
        size >= MIN_CHAPTER_BYTES,
        f"{name}: {size} bytes; minimum {MIN_CHAPTER_BYTES} bytes",
    )


def check_content_rules(name, text):
    check("`" not in text, f"{name}: raw Markdown backtick")
    check("|---|" not in text, f"{name}: raw Markdown table separator")
    check(
        not re.search(r"\b(?:TODO|TBD|PLACEHOLDER)\b", text, re.IGNORECASE),
        f"{name}: placeholder marker",
    )


def read_chapters(selected):
    master_path = ROOT / "report.roff"
    check(master_path.is_file(), "report.roff is missing")
    master = master_path.read_text(encoding="utf-8")
    check("[S" not in master and "http://" not in master and "https://" not in master, "master contains citation outside appendix")
    chunks = [master]
    for name in selected:
        path = ROOT / "chapters" / f"{name}.roff"
        check(path.is_file(), f"missing {path.relative_to(ROOT)}")
        text = path.read_text(encoding="utf-8")
        check_chapter_size(name, text)
        check_content_rules(name, text)
        check(f"@section {name}" in text, f"missing section marker: {name}")
        check(f".so chapters/{name}.roff" in master, f"master does not include {name}")
        if name in INSTRUCTIONAL:
            for heading in HEADINGS:
                check(heading in text, f"{name}: missing heading {heading}")
            for term in TERMS.get(name, []):
                check(term in text, f"{name}: missing required term {term}")
        if name == "18-references":
            check("[S" in text, "appendix has no sources")
        else:
            check("[S" not in text, f"{name}: citation outside appendix")
            check("http://" not in text and "https://" not in text, f"{name}: URL outside appendix")
        chunks.append(text)
    return "\n".join(chunks)


def check_sources(text):
    entries = re.findall(r"\[S(\d{2})\]\s+(https://[^\s]+)", text)
    ids = [sid for sid, _ in entries]
    check(bool(entries), "appendix has no source entries")
    check(len(ids) == len(set(ids)), "duplicate appendix source id")


def check_pdf():
    pdf = ROOT / "report.pdf"
    check(pdf.is_file() and pdf.stat().st_size > 1000, "PDF is missing or too small")
    with pdf.open("rb") as handle:
        check(handle.read(5) == b"%PDF-", "PDF header is invalid")
    fonts = run("pdffonts", str(pdf))
    check(fonts.returncode == 0, f"pdffonts failed: {fonts.stderr.strip()}")
    rows = [line.split() for line in fonts.stdout.splitlines()[2:] if line.strip()]
    check(bool(rows), "PDF has no font rows")
    check(all("iosevka" in " ".join(row).lower() for row in rows), "font fallback detected")
    check(all(len(row) >= 8 and row[-5] == "yes" for row in rows), "font is not embedded")
    text = run("pdftotext", "-enc", "UTF-8", str(pdf), "-")
    check(text.returncode == 0, f"pdftotext failed: {text.stderr.strip()}")
    for needle in ("moduláris", "Argon2id", "Diffie", "FIPS 140-3", "LibreSSL", "OpenSSH", "libsodium"):
        check(needle in text.stdout, f"PDF text missing {needle}")
    info = run("pdfinfo", str(pdf))
    check(info.returncode == 0, "pdfinfo failed")
    check("A4" in info.stdout and "595" in info.stdout and "842" in info.stdout, "PDF is not A4")
    bbox = run("pdftotext", "-bbox", str(pdf), "-")
    check(bbox.returncode == 0, "pdftotext -bbox failed")
    root = ET.fromstring(bbox.stdout)
    pages = [e for e in root.iter() if e.tag.rsplit("}", 1)[-1] == "page"]
    check(bool(pages), "PDF has no pages")
    for page_number, page in enumerate(pages, 1):
        for word in page.iter():
            if word.tag.rsplit("}", 1)[-1] != "word":
                continue
            check(float(word.attrib["xMin"]) >= 0, f"page {page_number}: negative x")
            check(float(word.attrib["xMax"]) <= float(page.attrib["width"]), f"page {page_number}: x overflow")
            check(float(word.attrib["yMin"]) >= 0, f"page {page_number}: negative y")
            check(float(word.attrib["yMax"]) <= float(page.attrib["height"]), f"page {page_number}: y overflow")
    render_dir = Path(tempfile.mkdtemp(prefix="render-", dir=ROOT / "build"))
    rendered = run("pdftoppm", "-png", "-r", "100", str(pdf), str(render_dir / "page"))
    check(rendered.returncode == 0, f"pdftoppm failed: {rendered.stderr.strip()}")
    check(len(list(render_dir.glob("page-*.png"))) == len(pages), "rendered page count mismatch")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--chapter")
    parser.add_argument("--source-only", action="store_true")
    args = parser.parse_args()
    check(args.chapter is None or args.chapter in CHAPTERS, "unknown chapter")
    selected = [args.chapter] if args.chapter else CHAPTERS
    text = read_chapters(selected)
    if len(selected) == len(CHAPTERS):
        check_sources(text)
    if not args.source_only:
        check(len(selected) == len(CHAPTERS), "PDF validation requires all chapters")
        check_pdf()
    if args.source_only and len(selected) == 1:
        print(f"PASS: source {selected[0]}")
    else:
        print(f"PASS: source checks ({len(selected)} chapters)")
        if not args.source_only:
            print("PASS: PDF checks")


if __name__ == "__main__":
    try:
        main()
    except (AssertionError, FileNotFoundError, KeyError, ET.ParseError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        sys.exit(1)
