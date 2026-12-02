import sys
from lib import *
import c01
c01.chapter_legend(); c01.chapter_sql(); c01.chapter_db()
for m in sys.argv[1:]:
    mod = __import__(m)
    mod.build()

save("content.json")
print(len(DOC), "blocks")
