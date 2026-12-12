#!/usr/bin/env bash
# Compile Tailwind (v3.4.16) and inline it, producing a self-contained index.html.
set -euo pipefail
cd "$(dirname "$0")"
npx -y tailwindcss@3.4.16 -c tailwind.config.js -i tw.css --minify -o /tmp/apx-tw.css
python3 - <<'PY'
import re
s = open('src.html').read()
css = open('/tmp/apx-tw.css').read()
s = re.sub(r'<!-- TW:START.*?<!-- TW:END -->', '<style>' + css.replace('\\', '\\\\') + '</style>', s, flags=re.S)
open('index.html', 'w').write(s)
PY
echo "built index.html ($(wc -c < index.html) bytes)"
