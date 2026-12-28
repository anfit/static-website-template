#!/usr/bin/env python3
"""Scan blocks/*/metadata.json and write blocks.json (the manifest the page renders).

Usage: python build.py [--check]   (--check fails if blocks.json is stale)
Stdlib only, Python >= 3.9. Listing settings (categories, sort) live in site.json.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent
BLOCKS_DIR = "blocks"
OUT = ROOT / "blocks.json"
SITE = ROOT / "site.json"
FOLDER_RE = re.compile(r"^(\d{4})-(\d{2})-([a-z0-9][a-z0-9-]*)$")
DATE_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
SORTS = {"date", "order"}


def load_site():
    site = json.loads(SITE.read_text(encoding="utf-8"))
    cats = site.get("categories")
    if not isinstance(cats, dict) or not cats:
        raise ValueError("site.json: 'categories' must map key -> label")
    if site.get("sort", "date") not in SORTS:
        raise ValueError(f"site.json: sort must be one of {sorted(SORTS)}")
    return site


def load(folder: Path, categories):
    m = FOLDER_RE.match(folder.name)
    if not m:
        raise ValueError(f"{folder.name}: folder must be named YYYY-MM-name (lowercase, hyphens)")
    meta_path = folder / "metadata.json"
    if not meta_path.is_file():
        raise ValueError(f"{folder.name}: missing metadata.json")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))

    for key in ("title", "summary", "category"):
        if not isinstance(meta.get(key), str) or not meta[key].strip():
            raise ValueError(f"{folder.name}: '{key}' is required")
    if meta["category"] not in categories:
        raise ValueError(f"{folder.name}: category must be one of {sorted(categories)} (see site.json)")

    date = meta.get("date") or f"{m.group(1)}-{m.group(2)}"
    if not DATE_RE.match(date):
        raise ValueError(f"{folder.name}: date must be YYYY-MM")

    cover = meta.get("cover")
    if cover and not (folder / cover).is_file():
        raise ValueError(f"{folder.name}: cover '{cover}' not found")

    base = f"{BLOCKS_DIR}/{folder.name}/"
    downloads = meta.get("downloads", [])
    if not isinstance(downloads, list):
        raise ValueError(f"{folder.name}: 'downloads' must be a list of file names")
    for name in downloads:
        if not isinstance(name, str) or ".." in Path(name).parts or not (folder / name).is_file() or Path(name).is_absolute():
            raise ValueError(f"{folder.name}: download '{name}' not found in the folder")

    link = meta.get("link") or base
    if not link.startswith(("https://", "http://", base)):
        if not (folder / link).exists():
            raise ValueError(f"{folder.name}: link '{link}' not found in the folder")
        link = base + link
    if link == base and not (folder / "index.html").is_file():
        raise ValueError(f"{folder.name}: no index.html (every block gets its own page, or set 'link')")

    return {
        "id": folder.name,
        "title": meta["title"].strip(),
        "summary": meta["summary"].strip(),
        "category": meta["category"],
        "tags": [str(t) for t in meta.get("tags", [])],
        "status": meta.get("status", ""),
        "date": date,
        "order": int(meta.get("order", 100)),
        "cover": base + cover if cover else None,
        "link": link,
        "external": link.startswith("http"),
    }


def build():
    site = load_site()
    items = []
    for folder in sorted((ROOT / BLOCKS_DIR).iterdir()):
        if not folder.is_dir() or folder.name[0] in "_.":
            continue
        item = load(folder, site["categories"])
        if json.loads((folder / "metadata.json").read_text(encoding="utf-8")).get("hidden"):
            continue
        items.append(item)
    if site.get("sort", "date") == "order":
        items.sort(key=lambda b: (b["order"], b["id"]))
    else:
        items.sort(key=lambda b: (b["date"], b["id"]), reverse=True)
    manifest = {
        "site": {
            "categories": site["categories"],
            "group_by_year": bool(site.get("group_by_year", False)),
        },
        "blocks": items,
    }
    return json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"


def main(argv):
    try:
        text = build()
    except (ValueError, json.JSONDecodeError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    if "--check" in argv:
        if not OUT.is_file() or OUT.read_text(encoding="utf-8") != text:
            print(f"{OUT.name} is stale; run python build.py", file=sys.stderr)
            return 1
        print("ok")
        return 0
    OUT.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {OUT.name}: {len(json.loads(text)['blocks'])} block(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
