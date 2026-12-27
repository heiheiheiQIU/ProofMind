"""Assemble only tracked runtime and jury materials; never package the worktree."""
import io
import re
import subprocess
import zipfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=root)


def packed(files):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, content in sorted(files.items()):
            z.writestr(zipfile.ZipInfo(name), content, compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(buf) as z:
        for key, data in files.items():
            if z.read(key) != data:
                raise ValueError(key)
    return buf.getvalue()


rev = git("rev-parse", "--short", "HEAD").decode().strip()
paths = git("ls-tree", "-r", "--name-only", "HEAD", "--", "defense-check").decode().splitlines()
if any(not re.fullmatch(r"defense-check/((README|SKILL)\.md|(?:references|templates|examples|scripts|tests)/[\w./-]+\.(md|json|py))", p) for p in paths):
    raise ValueError("Unexpected archive member")
files = {p: git("show", "HEAD:" + p) for p in paths}
# Keep the internal chronological log in Git; distribute a de-identified summary.
files["defense-check/tests/results.md"] = git("show", "HEAD:release/results.md")
files["00-START.txt"] = git("show", "HEAD:release/00-START.txt")
files["00-ProofMind-Report.pdf"] = git("show", "HEAD:release/ProofMind-Brief.pdf")
runtime = {p: v for p,v in files.items() if p == "defense-check/SKILL.md" or
           p.startswith(("defense-check/references/", "defense-check/templates/", "defense-check/scripts/"))}
if len(runtime) != 14:
    raise ValueError("Review changed runtime inventory")
files["START.html"] = git("show", "HEAD:release/START.html")
files["TeleAgent.zip"] = packed(runtime)
for link in re.findall('href="([^"]+)"', files["START.html"].decode()):
    if link not in files:
        raise ValueError(link)
dist = root / "dist"
dist.mkdir(exist_ok=True)
for name, data in [("ProofMind", packed(files)), ("TeleAgent", files["TeleAgent.zip"])]:
    path = dist / f"{name}-{rev}.zip"
    path.write_bytes(data)
    print(path.name, len(data))
