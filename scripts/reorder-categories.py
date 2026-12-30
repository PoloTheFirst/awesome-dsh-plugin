"""Reorder plugin categories from one target list.

Rewrites the two places the taxonomy is declared — CAT_IDS in
scripts/lib/entries.mjs (build-site.mjs imports it from there) and both
`categories` blocks in site/locales.mjs — then regenerates the READMEs.

The READMEs are generated from data/plugins/*.yml, so this no longer edits
them directly; editing them by hand would be undone by the next
generate-readme.mjs run.

    python3 scripts/reorder-categories.py ui,theme,model,...
"""

import re
import shutil
import subprocess
import sys
from pathlib import Path

TARGET = sys.argv[1].split(",")

node = shutil.which("node")
if not node or not Path(node).is_absolute():
    raise SystemExit("Node.js must be available on an absolute PATH entry")
locales = Path("site/locales.mjs")
loc = locales.read_text(encoding="utf-8")
blocks = re.findall(r"categories: \{(.*?)\n    \},", loc, re.DOTALL)
if len(blocks) != 2:
    raise SystemExit("Expected exactly two locale category blocks")
names = [dict(re.findall(r"(\w+): '([^']+)'", b)) for b in blocks]
EN, ZH = names
if len(TARGET) != len(EN) or set(EN) != set(TARGET) or set(EN) != set(ZH):
    raise SystemExit("Use each category exactly once in both locales")

p = Path("scripts/lib/entries.mjs")
s = p.read_text(encoding="utf-8")
s2, n = re.subn(
    r"^export const CAT_IDS = \[[^\]]*\]",
    "export const CAT_IDS = [" + ", ".join(f"'{c}'" for c in TARGET) + "]",
    s,
    count=1,
    flags=re.MULTILINE,
)
if n != 1:
    raise SystemExit(f"CAT_IDS not found in {p}")
p.write_text(s2, encoding="utf-8")
print(p, "updated")

for blk, d in zip(blocks, names, strict=True):
    loc = loc.replace(blk, "\n" + "\n".join(f"      {c}: '{d[c]}'," for c in TARGET), 1)
locales.write_text(loc, encoding="utf-8")
print("site/locales.mjs updated")

subprocess.run([node, "scripts/generate-readme.mjs"], check=True)  # noqa: S603 -- Absolute Node path and fixed generator, no category arguments
print("CAT_IDS =", TARGET)
