"""Check off TODO.md items by plan line and refresh the per-section counts.

uv run tools/todo.py 370 405 407        # mark done
uv run tools/todo.py                    # refresh counts only
"""

import re
import sys
from pathlib import Path

path = Path("TODO.md")
lines = path.read_text(encoding="utf8").split("\n")
for wanted in sys.argv[1:]:
    hits = [
        i
        for i, x in enumerate(lines)
        if re.search(rf"<!-- plan:(\d+,)*{wanted}(,\d+)* -->", x)
    ]
    hits = [i for i in hits if lines[i].startswith("- [")]
    if len(hits) != 1:
        raise SystemExit(f"plan:{wanted} matches {len(hits)} checklist entries")
    lines[hits[0]] = lines[hits[0]].replace("- [ ]", "- [x]", 1)

counts, section = {}, None
for line in lines:
    if line.startswith("## "):
        section = line[3:].strip()
        counts[section] = [0, 0]
    elif section and line.startswith("- ["):
        counts[section][line.startswith("- [x]")] += 1
for i, line in enumerate(lines):
    if (row := re.match(r"\| \[(.+?)\]\((#.+?)\) \|", line)) and row[1] in counts:
        todo, done = counts[row[1]]
        lines[i] = f"| [{row[1]}]({row[2]}) | {todo} | {done} |"
path.write_text("\n".join(lines), encoding="utf8", newline="\n")
