"""Build the pinned text fallback from tracked files only."""
import hashlib
import re
import subprocess
import zipfile
from pathlib import Path

root = Path(__file__).resolve().parents[3]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=root)


def read(path):
    return git("show", "HEAD:" + path).decode("utf-8-sig").replace("\r\n", "\n")


rev = git("rev-parse", "--short", "HEAD").decode().strip()
entry = read("defense-check/SKILL.md")
refs = re.findall(r"\]\(((?:references|templates)/[\w-]+\.md)\)", entry)
if len(set(refs)) != 8:
    raise ValueError("Review changed resource list before packing")
content = {"defense-check/SKILL.md": entry}
body = entry.split("---\n", 2)[2]
for ref in refs:
    content["defense-check/" + ref] = read("defense-check/" + ref)
    body = body.replace("](" + ref + ")", "]（见下文 " + ref + "）")
    body += "\n## " + ref + "\n\n" + content["defense-check/" + ref]
content["ProofMind-text.md"] = "请按以下规则运行知底。所有关联资源已内嵌在下文，无需打开文件。先等待我发送项目材料。\n\n" + body
for name in ("README.md", "checks.md", "demo.md"):
    content[name] = read("handoffs/A/candidate/" + name)
folder = root / "dist"
folder.mkdir(exist_ok=True)
out = folder / ("ProofMind-text-" + rev + ".zip")
with zipfile.ZipFile(out, "w") as z:
    for name, data in content.items():
        z.writestr(zipfile.ZipInfo(name), data.encode(), compress_type=zipfile.ZIP_DEFLATED)
with zipfile.ZipFile(out) as z:
    if z.testzip() or set(z.namelist()) != set(content):
        raise ValueError("Archive verification failed")
    for name, data in content.items():
        if z.read(name).decode() != data:
            raise ValueError(name)
print(out.name, len(content), hashlib.sha256(out.read_bytes()).hexdigest())
