#!/usr/bin/env python3
"""site-doctor: a pre-deploy gate for hand-maintained static sites.

Checks a static site directory before you deploy it, so a broken page
never overwrites a working one. Zero dependencies, Python 3.9+.

Usage:
    python3 site_doctor.py [site_dir] [--config site-doctor.json]

Exit code 0 means every check passed. Any failure exits 1 and prints
exactly which page broke which rule.
"""
import json
import pathlib
import re
import sys

DEFAULTS = {
    # Substrings that must never ship: placeholders and local path leaks.
    "forbidden": ["TODO", "Lorem ipsum", "file://", "sandbox://"],
    # Every page must carry a share cover image of at least this size.
    "cover_name": "cover.png",
    "cover_min_bytes": 1000,
    # og:image must point at {base_url}/{subdir}/{cover_name}.
    "base_url": "",
    # Optional manifest file whose entries must match subdirectories 1:1.
    "manifest": "",
    "manifest_key": "slug",
    # Homepage size budget in bytes (0 disables).
    "home_max_bytes": 0,
}


def load_config(site):
    cfg = dict(DEFAULTS)
    for candidate in (site / "site-doctor.json", pathlib.Path("site-doctor.json")):
        if candidate.exists():
            cfg.update(json.loads(candidate.read_text(encoding="utf-8")))
            break
    return cfg


def main(argv):
    site = pathlib.Path(argv[1] if len(argv) > 1 else "site")
    cfg = load_config(site)
    fails = []

    def check(ok, msg):
        print(("PASS " if ok else "FAIL ") + msg)
        if not ok:
            fails.append(msg)

    home = site / "index.html"
    check(home.exists() and home.stat().st_size > 500, "home index.html exists and is non-trivial")
    home_html = home.read_text(encoding="utf-8") if home.exists() else ""
    check('name="viewport"' in home_html, "home has a viewport meta (mobile reading)")
    if cfg["home_max_bytes"]:
        size = home.stat().st_size if home.exists() else 0
        check(size <= cfg["home_max_bytes"],
              f"home within size budget {cfg['home_max_bytes']}B (now {size}B)")

    subdirs = sorted(d for d in site.iterdir() if d.is_dir()) if site.exists() else []
    check(len(subdirs) >= 1, f"at least one subdirectory (now {len(subdirs)})")

    for d in subdirs:
        idx = d / "index.html"
        check(idx.exists() and idx.stat().st_size > 1000, f"/{d.name}/index.html exists and is non-trivial")
        if not idx.exists():
            continue
        html = idx.read_text(encoding="utf-8")
        check(bool(re.search(r"<title>[^<]{2,}</title>", html)), f"/{d.name}/ has a title")
        check('name="viewport"' in html, f"/{d.name}/ has a viewport meta")
        check(f'href="/{d.name}/"' in home_html or f'href="{d.name}/"' in home_html,
              f"home directory links to /{d.name}/")
        cover = d / cfg["cover_name"]
        check(cover.exists() and cover.stat().st_size > cfg["cover_min_bytes"],
              f"/{d.name}/{cfg['cover_name']} exists and is non-trivial")
        if cfg["base_url"]:
            want = f'og:image" content="{cfg["base_url"].rstrip("/")}/{d.name}/{cfg["cover_name"]}"'
            check(want in html, f"/{d.name}/ og:image points at its own cover")
        for bad in cfg["forbidden"]:
            check(bad not in html, f"/{d.name}/ ships no placeholder or local path: {bad}")

    if cfg["manifest"]:
        manifest_path = site.parent / cfg["manifest"]
        if not manifest_path.exists():
            manifest_path = site / cfg["manifest"]
        check(manifest_path.exists(), f"manifest {cfg['manifest']} exists")
        if manifest_path.exists():
            entries = json.loads(manifest_path.read_text(encoding="utf-8"))
            if isinstance(entries, dict):
                entries = entries.get("pages", [])
            slugs = {e[cfg["manifest_key"]] for e in entries}
            dirs = {d.name for d in subdirs}
            check(slugs == dirs, f"manifest entries match subdirectories 1:1 "
                                 f"(manifest-only {sorted(slugs - dirs)}, dir-only {sorted(dirs - slugs)})")

    print(f"\n{len(fails)} failure(s)" if fails else "\nAll checks passed. Safe to deploy.")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
