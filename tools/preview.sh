#!/bin/bash
# packs the private copy: same app, no install files, no link preview tags
set -e; cd "$(dirname "$0")/.."; O=/home/user/xmas/preview; rm -rf /home/user/xmas/preview.new
VITE_PREVIEW=1 npx vite build --outDir /home/user/xmas/preview.new --emptyOutDir --base ./ | tail -3
cd /home/user/xmas/preview.new; rm -f sw.js manifest.webmanifest share.jpg badge.png apple-touch-icon.png icon-512.png; rm -f assets/*cyrillic*
python3 - <<'P'
import re; s=open('index.html').read(); s=re.sub(r'<link rel="(manifest|apple-touch-icon)"[^>]*>','',s); s=re.sub(r'<meta (property="og:|name="twitter:|name="apple-)[^>]*>','',s); open('index.html','w').write(s)
P
rm -rf "$O.old"; [ -d "$O" ] && mv "$O" "$O.old"; mv /home/user/xmas/preview.new "$O"; du -sh "$O"; ls "$O/assets"
