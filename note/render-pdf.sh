#!/usr/bin/env bash
# Render note.html to a PDF with headless Chrome. Paper size comes from the CSS @page rule.
# Usage: ./render-pdf.sh [a4|letter]      (default a4)  ->  out/note-a4.pdf or out/note-letter.pdf
set -euo pipefail
cd "$(dirname "$0")"
PAPER="${1:-a4}"
CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
mkdir -p out
QUERY=""; [ "$PAPER" = "letter" ] && QUERY="?paper=letter"
"$CHROME" --headless=new --disable-gpu --no-pdf-header-footer --virtual-time-budget=3000 \
  --print-to-pdf="$PWD/out/note-$PAPER.pdf" "file://$PWD/note.html$QUERY" 2>/dev/null
echo "wrote out/note-$PAPER.pdf"
