#!/bin/bash
# Einrichtung auf einem frischen Rechner oder Server (Debian/Ubuntu): Programme, Schriften, Python-Pakete.
set -e
cd "$(dirname "$0")"
if ! python3 -c "import cairocffi" 2>/dev/null; then
  command -v apt-get >/dev/null && (apt-get install -y -qq libcairo2 fontconfig >/dev/null 2>&1 || true)
  pip install -q -r requirements.txt
fi
mkdir -p ~/.fonts && cp generator/fonts/*.ttf ~/.fonts/ && fc-cache -f
python3 -c "import cairocffi, shapely, PIL, requests; print('Kartengenerator bereit.')"
