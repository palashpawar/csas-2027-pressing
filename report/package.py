"""Build the anonymous PDF and the submission ZIP, and refuse to finish if either breaks a rule.

Usage: .venv/bin/python report/package.py      (needs pandoc and xelatex; not part of the submission itself)
Writes submission/the_second_before_the_first_touch.zip.
"""
import json
import re
import subprocess
import sys
import tempfile
import zipfile
import zlib
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
REPORT, OUT = ROOT / "report", ROOT / "submission"
OUT.mkdir(exist_ok=True)
CODE = """README.md analysis_plan.md next_test.md requirements.txt .env.example csas/__init__.py csas/config.py csas/api.py csas/load.py
csas/tracking.py csas/approach.py csas/outcomes.py csas/effects.py scripts/_path.py scripts/00_list_editions.py
scripts/01_download.py scripts/02_build_tables.py scripts/06_go_hold.py scripts/07_teams.py scripts/08_go_figures.py
scripts/09_after_the_fact.py scripts/10_new_matches.py tests/test_go_hold.py tool/go_or_hold.html""".split()

pdf = OUT / "report.pdf"


def build(target, *extra):
    subprocess.run(["pandoc", "report.md", "-o", str(target), "--pdf-engine=xelatex", "--resource-path=.:../outputs/figures",
                    "-H", "header.tex", "--shift-heading-level-by=-1", "--number-sections", *extra], cwd=REPORT, check=True)


build(pdf)
# Justified lines get squeezed until words run together when read back, so count from a left-aligned copy.
# Figure 2's sideways label is read as loose letters, so the count runs slightly high and can differ by about 13 between builds.
with tempfile.TemporaryDirectory() as tmp:
    (Path(tmp) / "ragged.tex").write_text(r"\AtBeginDocument{\raggedright}")
    build(Path(tmp) / "count.pdf", "-H", str(Path(tmp) / "ragged.tex"))
    text = subprocess.run(["gs", "-q", "-sDEVICE=txtwrite", "-o", "-", str(Path(tmp) / "count.pdf")], capture_output=True,
                          text=True, errors="replace", check=True).stdout
words = len(re.findall(r"[A-Za-z0-9][\w.,%'’/-]*", text))   # everything on the page: captions, tables, references
glued = [w for w in text.split() if len(w) > 25]

secrets = [l.split("=", 1)[1].strip().strip('"') for l in (ROOT / ".env").read_text().splitlines() if "=" in l]
banned = [s for s in secrets if s] + ["palash", "pawar", "utexas", "/Users/", "texas", "longhorn", "claude", "anthropic"]
problems = [f"report has {words} words, the limit is 3000"] if words > 3000 else []
problems += [f"words run together when read back, so the count is too low: {glued[:3]}"] if glued else []
sources = {f"code/{f}": (ROOT / f).read_bytes() for f in CODE} | {"report.pdf": pdf.read_bytes()}
for name, blob in sources.items():
    if name == "report.pdf":   # metadata hides in compressed streams
        blob += b"".join(zlib.decompressobj().decompress(x) for x in re.findall(rb"stream\r?\n(x.*?)endstream", blob, re.S))
        pdf_all = blob
    body = blob.decode("utf-8", "ignore") + (text if name == "report.pdf" else "")
    problems += [f"{name} contains a banned string (#{i})" for i, b in enumerate(banned) if b.lower() in body.lower()]
    if name.endswith((".csv", ".parquet", ".jsonl")) or name.endswith("/.env"):
        problems.append(f"{name} must not be submitted")
if re.search(rb"/Author\s*[(<]\s*[^)>\s]", pdf_all):
    problems.append("the PDF has an author in its metadata")
curve = pd.read_csv(ROOT / "outputs/tables/go_curve.csv").set_index(["split", "to"])
for band in json.loads(re.search(r'id="bands">(.*?)</script>', (ROOT / "tool/go_or_hold.html").read_text(), re.S)[1]):
    for league, split in (("NWSL", "NWSL held out"), ("WSL", "WSL")):
        r = curve.loc[(split, band["to"])]
        want = [r["effect"], r["effect"] - 1.96 * r["se"], r["effect"] + 1.96 * r["se"], r["n"]]
        if any(abs(a - b) > 0.051 for a, b in zip(band[league], want)):
            problems.append(f"the tool's {league} numbers up to {band['to']} m don't match go_curve.csv")
if problems:
    sys.exit("NOT PACKAGED:\n  " + "\n  ".join(problems))

target = OUT / "the_second_before_the_first_touch.zip"
with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
    for name, blob in sources.items():
        z.writestr(zipfile.ZipInfo(f"the_second_before_the_first_touch/{name}", (2027, 1, 1, 0, 0, 0)), blob, zipfile.ZIP_DEFLATED)
print(f"{words} words, {len(sources)} files, {target.stat().st_size / 1e6:.1f} MB\n{target}")
