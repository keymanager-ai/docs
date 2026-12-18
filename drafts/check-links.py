#!/usr/bin/env python3
"""Validate the KryptoVault docs site: navigation, internal links, images.

Run from the docs repo root:  python3 drafts/check-links.py

Checks:
  1. docs.json is valid JSON and every navigation entry resolves to a file.
  2. Every internal link / href in every .mdx page resolves to a page in nav
     (or a static asset that exists).
  3. Image references resolve to real files.
  4. Pages on disk that are not in navigation (except index.mdx).
  5. Frontmatter: every page has a title and a description.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def fail(msg):
    print(f"  ✗ {msg}")
    return 1

def ok(msg):
    print(f"  ✓ {msg}")

# --- 1. Navigation -------------------------------------------------------
errors = 0
try:
    with open(os.path.join(ROOT, "docs.json")) as f:
        nav = json.load(f)
    print("docs.json: valid JSON")
except Exception as e:
    print(f"✗ docs.json is not valid JSON: {e}")
    sys.exit(1)

nav_pages = set()
def walk(pages):
    for p in pages:
        if isinstance(p, dict):  # nested group
            walk(p.get("pages", []))
        else:
            nav_pages.add(p)

tabs = nav.get("navigation", {}).get("tabs", [])
for t in tabs:
    for g in t.get("groups", []):
        walk(g.get("pages", []))

for p in sorted(nav_pages):
    path = os.path.join(ROOT, p + ".mdx")
    if not os.path.exists(path):
        errors += fail(f"nav entry missing on disk: {p}")

print(f"navigation: {len(nav_pages)} pages, all resolve" if errors == 0 else "")

# --- 2. Collect mdx files ------------------------------------------------
mdx_files = []
for dirpath, dirnames, filenames in os.walk(ROOT):
    dirnames[:] = [d for d in dirnames if d not in (".git", ".claude", "drafts", "node_modules", "logo")]
    for fn in filenames:
        if fn.endswith(".mdx"):
            mdx_files.append(os.path.join(dirpath, fn))

disk_pages = set()
for f in mdx_files:
    rel = os.path.relpath(f, ROOT)[:-4]  # strip .mdx
    if rel == "index":
        continue
    disk_pages.add(rel)

orphan = disk_pages - nav_pages
if orphan:
    for p in sorted(orphan):
        errors += fail(f"page on disk but not in navigation: {p}")

# --- 3. Links and images in pages ---------------------------------------
LINK_RE = re.compile(r'\]\((/[^)\s]+)\)')
HREF_RE = re.compile(r'href=["\'](/[^"\']+)["\']')
IMG_RE = re.compile(r'!\[[^\]]*\]\((/[^)\s]+)\)')
FRONT_RE = re.compile(r'^---\n(.*?)\n---\n', re.DOTALL)

valid_targets = set(nav_pages) | {"index"}
static_assets = set()
for dirpath, dirnames, filenames in os.walk(ROOT):
    dirnames[:] = [d for d in dirnames if d not in (".git", ".claude", "drafts", "node_modules")]
    for fn in filenames:
        rel = os.path.relpath(os.path.join(dirpath, fn), ROOT)
        static_assets.add(rel)

anchor_bad = []
frontmatter_bad = []
for f in sorted(mdx_files):
    rel = os.path.relpath(f, ROOT)[:-4]
    with open(f) as fh:
        content = fh.read()

    m = FRONT_RE.match(content)
    if m:
        has_title = re.search(r'^title:', m.group(1), re.MULTILINE)
        has_desc = re.search(r'^description:', m.group(1), re.MULTILINE)
        if not has_title or not has_desc:
            frontmatter_bad.append(f"{rel}: missing {'title' if not has_title else 'description'}")
    else:
        frontmatter_bad.append(f"{rel}: no frontmatter")

    for target in LINK_RE.findall(content) + HREF_RE.findall(content):
        t = target.lstrip("/")
        t = t.split("#")[0].split("?")[0]
        if not t:
            continue
        if t in valid_targets:
            continue
        if t in static_assets:
            continue
        errors += fail(f"{rel}: broken link -> /{t}")

    for img in IMG_RE.findall(content):
        t = img.lstrip("/")
        if t not in static_assets:
            errors += fail(f"{rel}: broken image -> {img}")

for b in frontmatter_bad:
    errors += fail(b)

# --- 4. Secret scan (basic) ---------------------------------------------
SECRET_RE = re.compile(r'(sk-[A-Za-z0-9]{20,}|xoxb-[A-Za-z0-9-]{20,})')
ST_RE = re.compile(r'st\.[0-9a-f]{32,}')
for f in mdx_files:
    with open(f) as fh:
        c = fh.read()
    for m in SECRET_RE.finditer(c):
        errors += fail(f"{os.path.relpath(f, ROOT)}: possible real secret value: {m.group(0)[:12]}…")
    for m in ST_RE.finditer(c):
        # Example tokens in API docs are expected; verify by hand that they are synthetic.
        print(f"  ⚠ {os.path.relpath(f, ROOT)}: example st. token (verify synthetic): {m.group(0)[:12]}…")

print()
if errors:
    print(f"FAILED: {errors} problem(s)")
    sys.exit(1)
print(f"PASSED: {len(mdx_files)} mdx files, {len(nav_pages)} nav pages, links/frontmatter/secrets clean")
