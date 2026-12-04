"""Convert the episode woff2 fonts to TTF in ~/.fonts and build a ligature-free
JetBrains Mono ("JetBrains Mono NoLig") so Text() glyph indices == characters."""
import glob, os
from fontTools.ttLib import TTFont
dst = os.path.expanduser("~/.fonts"); os.makedirs(dst, exist_ok=True)
for f in glob.glob("/tmp/w/fonts/*.woff2"):
    t = TTFont(f); t.flavor = None
    t.save(os.path.join(dst, os.path.basename(f).replace(".woff2", ".ttf")))
t = TTFont("/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Regular.ttf")
if "GSUB" in t: del t["GSUB"]
for r in t["name"].names:
    if r.nameID in (1, 4, 16): r.string = "JetBrains Mono NoLig"
    if r.nameID == 6: r.string = "JetBrainsMonoNoLig-Regular"
t.save(os.path.join(dst, "JetBrainsMonoNoLig-Regular.ttf"))
