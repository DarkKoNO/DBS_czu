set -e
python3 build.py c04 c05 c06 c07 c08 c09 c10 c11 c12 c13 c14 c15 c16 c17 c18 c19 c20 c21
node render.js content.json test.docx
rm -f test.pdf pg-*.jpg sheet*.jpg
timeout 300 python3 /root/.claude/skills/synced/*/docx/scripts/office/soffice.py --headless --convert-to pdf test.docx >/dev/null 2>&1
pdfinfo test.pdf | grep Pages
pdftoppm -jpeg -r 50 test.pdf pg
python3 - <<'P'
from PIL import Image
import glob
fs=sorted(glob.glob('pg-*.jpg'))
w,h=Image.open(fs[0]).size
per=12
for k in range(0,len(fs),per):
    m=Image.new('RGB',(w*6,h*2),'white')
    for i,f in enumerate(fs[k:k+per]):
        m.paste(Image.open(f),((i%6)*w,(i//6)*h))
    m.save(f'sheet{k//per:02d}.jpg')
P
