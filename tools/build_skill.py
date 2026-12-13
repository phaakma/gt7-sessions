"""Embed .claude/skills/gt7-lap-compare/compare_laps.py in that skill's SKILL.md, so SKILL.md can be
uploaded on its own to another agent (ChatGPT, Copilot) and still carry the script.

Usage:
  uv run --isolated --no-project --managed-python python -I tools/build_skill.py
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, ".claude", "skills", "gt7-lap-compare")
md_path = os.path.join(SKILL, "SKILL.md")
code = open(os.path.join(SKILL, "compare_laps.py"), encoding="utf-8").read().rstrip("\n")
md = open(md_path, encoding="utf-8").read()
pat = re.compile(r"(<!-- BEGIN compare_laps\.py[^\n]*-->\n).*?(<!-- END compare_laps\.py -->)", re.S)
if not pat.search(md):
    raise SystemExit("build_skill: markers not found in SKILL.md")
md = pat.sub(lambda m: m.group(1) + "```python\n" + code + "\n```\n" + m.group(2), md)
open(md_path, "w", encoding="utf-8", newline="\n").write(md)
print(f"wrote {md_path}: compare_laps.py embedded ({code.count(chr(10)) + 1} lines)")
