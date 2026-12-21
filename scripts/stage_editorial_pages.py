#!/usr/bin/env python3
"""Assemble the static Pages tree without editing any original source file."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path
from xml.etree import ElementTree as ET

EXCLUDE = {
    "scripts/generate_editorial_rss.py",
    "scripts/generate_instagram_editorial.py",
    "scripts/test_instagram_editorial.py",
    "docs/instagram-editorial.md",
    "scripts/test_editorial_rss.py",
    "scripts/stage_editorial_pages.py",
    "docs/rss-editorial.md",
    "docs/rss-pages-production.yml.example",
    "docs/rss-pages-activation.md",
    "rss.xml",
}

def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, default=Path("."))
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--rss", type=Path, required=True)
    a = p.parse_args()
    root, out, rss = a.root.resolve(), a.output.resolve(), a.rss.resolve()
    if out == root or root in out.parents or out.exists():
        p.error("output must be a new directory outside repository")
    tree = ET.parse(rss)
    assert tree.getroot().tag == "rss" and tree.findtext("channel/link") == "https://www.youpconsultoria.com/"
    paths = subprocess.check_output(["git", "-C", str(root), "ls-files", "-z"]).decode("utf-8").split("\0")
    public = sorted({x for x in paths if x and x not in EXCLUDE and not x.startswith(".github/")})
    assert {"index.html", "CNAME", ".nojekyll", "sitemap.xml"}.issubset(public)
    out.mkdir(parents=True)
    manifest = {}
    for name in public:
        source, dest = root / name, out / name
        if source.is_symlink() or not source.is_file() or root not in source.resolve().parents or out not in dest.resolve().parents:
            raise ValueError("Unexpected tracked path: "+name)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, dest)
        original_hash = digest(source)
        if digest(dest) != original_hash:
            raise ValueError("Content mismatch: "+name)
        manifest[name] = original_hash
    shutil.copy2(rss, out / "rss.xml")
    actual = {x.relative_to(out).as_posix() for x in out.rglob("*") if x.is_file()}
    assert actual == set(public) | {"rss.xml"}
    assert (out/"CNAME").read_text(encoding="utf-8").strip() == "www.youpconsultoria.com"
    # Editorial templates inherit the approved menu through the index header.
    # Report exceptions without interrupting time-sensitive publishing.
    editorial_without_translation = []
    for name in public:
        if not re.fullmatch(r"(?:materia|coluna|artigo)-[^/]+\.html", name):
            continue
        page = (out / name).read_text(encoding="utf-8", errors="replace")
        if re.search(r"""http-equiv\s*=\s*["']refresh["']""", page, re.I):
            continue
        if ('youp-editorial-lang notranslate' not in page and
                not ('nav.outerHTML' in page and 'header-global' in page
                     and 'googleTranslateElementInit' in page)):
            editorial_without_translation.append(name)
    if editorial_without_translation:
        print("::warning::Páginas fora do cabeçalho padrão de tradução: "
              + ", ".join(editorial_without_translation))
    print(json.dumps({"preserved_files":len(public),"total_files":len(actual),"rss_items":len(tree.findall("channel/item")),"rss_sha256":digest(out/"rss.xml")}, sort_keys=True))
if __name__ == "__main__":
    main()
