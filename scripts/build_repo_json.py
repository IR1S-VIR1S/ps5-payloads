#!/usr/bin/env python3
"""Rebuild repo.json from the latest GitHub release of each source in sources.json.

Picks one .elf asset per source (the first whose name matches `asset_regex`, or
the first ending in .elf), records the pinned download URL, version tag, release
date and sha256, and writes repo.json. Checksums are only re-downloaded when a
source's version tag changes; otherwise the previous checksum is reused. On a
per-source failure the previous entry is kept so the manifest never loses a
payload over a transient error.
"""
import json, os, re, sys, urllib.request, hashlib, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "sources.json"
OUT = ROOT / "repo.json"
TOKEN = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
API = "https://api.github.com"


def api(path):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "ps5-payloads-sync"}
    if TOKEN:
        headers["Authorization"] = "Bearer " + TOKEN
    req = urllib.request.Request(API + path, headers=headers)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def latest_release(repo):
    # Newest non-draft release, including prereleases (many PS5 homebrew repos
    # ship their current build as a prerelease, which /releases/latest skips).
    rels = [r for r in api("/repos/%s/releases?per_page=30" % repo) if not r.get("draft")]
    if rels:
        rels.sort(key=lambda r: r.get("published_at") or r.get("created_at") or "", reverse=True)
        return rels[0]
    return api("/repos/%s/releases/latest" % repo)


def pick_asset(assets, regex):
    if regex:
        rx = re.compile(regex)
        for a in assets:
            if rx.search(a["name"]):
                return a
        return None
    for a in assets:
        if a["name"].lower().endswith(".elf"):
            return a
    return None


def sha256_url(url):
    h = hashlib.sha256()
    req = urllib.request.Request(url, headers={"User-Agent": "ps5-payloads-sync"})
    with urllib.request.urlopen(req, timeout=300) as r:
        for chunk in iter(lambda: r.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    sources = json.loads(SRC.read_text())
    existing = {}
    if OUT.exists():
        try:
            for p in json.loads(OUT.read_text()).get("payloads", []):
                existing[p.get("id")] = p
        except Exception:
            pass

    payloads, errors = [], []
    for s in sources:
        sid = s["id"]
        try:
            rel = latest_release(s["repo"])
            tag = rel["tag_name"]
            date = (rel.get("published_at") or "")[:10]
            asset = pick_asset(rel.get("assets", []), s.get("asset_regex"))
            if not asset:
                raise RuntimeError("no matching .elf asset in %s" % tag)
            prev = existing.get(sid)
            if prev and prev.get("version") == tag and prev.get("checksum"):
                checksum = prev["checksum"]
            else:
                checksum = sha256_url(asset["browser_download_url"])
            payloads.append({
                "id": sid,
                "name": s["name"],
                "filename": asset["name"],
                "url": asset["browser_download_url"],
                "description": s.get("description", ""),
                "version": tag,
                "last_update": date,
                "category": s.get("category", ""),
                "checksum": checksum,
                "author": s.get("author", ""),
                "details_url": "https://github.com/%s" % s["repo"],
                "source": "https://github.com/%s/releases" % s["repo"],
            })
        except Exception as e:
            errors.append("%s: %s" % (sid, e))
            if sid in existing:
                payloads.append(existing[sid])

    if not payloads:
        print("ERROR: no payloads resolved: " + "; ".join(errors), file=sys.stderr)
        sys.exit(1)

    OUT.write_text(json.dumps({"name": "ps5-payloads", "payloads": payloads}, indent=2) + "\n")
    if errors:
        print("WARN: " + "; ".join(errors), file=sys.stderr)
    print("wrote %s with %d payloads" % (OUT.name, len(payloads)))


if __name__ == "__main__":
    main()
