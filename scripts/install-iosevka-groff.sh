#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
FONT_ROOT="$ROOT/.groff-font"
BUILD="$FONT_ROOT/build"
DEVPDF="$FONT_ROOT/devpdf"
GROFF_HOME="$(brew --prefix groff)/share/groff/current/font"
FONT_DIR="$HOME/Iosevka"

for tool in fontforge afmtodit; do
  command -v "$tool" >/dev/null 2>&1 || {
    printf 'missing required tool: %s\n' "$tool" >&2
    exit 1
  }
done

for file in DESC download; do
  test -f "$GROFF_HOME/devpdf/$file" || {
    printf 'missing groff file: %s\n' "$GROFF_HOME/devpdf/$file" >&2
    exit 1
  }
done

mkdir -p "$BUILD" "$DEVPDF"
cp "$GROFF_HOME/devpdf/DESC" "$DEVPDF/DESC"
cp "$GROFF_HOME/devpdf/download" "$DEVPDF/download"

while IFS='|' read -r ttf groff_name; do
  [[ -n "$ttf" ]] || continue
  src="$FONT_DIR/$ttf"
  base="${ttf%.ttf}"
  test -s "$src" || {
    printf 'missing font: %s\n' "$src" >&2
    exit 1
  }

  rm -f "$BUILD/$base.pfa" "$BUILD/$base.afm"
  (
    cd "$BUILD"
    fontforge -lang=ff -c "Open(\"$src\"); Generate(\"$base.pfa\");"
  )

  afm="$BUILD/$base.afm"
  pfa="$BUILD/$base.pfa"
  test -s "$afm" && test -s "$pfa" || {
    printf 'FontForge did not produce AFM/PFA for %s\n' "$ttf" >&2
    exit 1
  }

  (
    cd "$DEVPDF"
    afmtodit "$afm" "$GROFF_HOME/devpdf/map/text.map" "$groff_name"
  )
  cp "$pfa" "$DEVPDF/$base.pfa"

  internal="$(awk '$1 == "internalname" { print $2; exit }' "$DEVPDF/$groff_name")"
  test -n "$internal" || {
    printf 'no internalname in %s\n' "$DEVPDF/$groff_name" >&2
    exit 1
  }
  printf '\t%s\t%s\n' "$internal" "$base.pfa" >> "$DEVPDF/download"
done <<'EOF'
ldfont-Regular.ttf|IosevkaLdR
ldfont-Italic.ttf|IosevkaLdI
ldfont-Bold.ttf|IosevkaLdB
ldfont-BoldItalic.ttf|IosevkaLdBI
EOF

printf 'Installed Iosevka ld groff fonts in %s\n' "$DEVPDF"
