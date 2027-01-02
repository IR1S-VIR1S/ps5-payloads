#!/usr/bin/env python3
"""Rebuild repo.json from the GitHub releases of each source in sources.json.

For every source it lists two channels as separate entries:
  - the newest stable release (prerelease=false), and
  - the newest prerelease, but only when it is newer than the stable build.
A source that has only prereleases is listed once (its newest release). Each
entry picks one .elf asset (asset_regex, else the first ending in .elf) and
records the pinned URL, version tag, release date and sha256. Checksums are
only re-downloaded when an entry's version changes; otherwise the previous
checksum is reused. On a per-source error the previous entries are kept.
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


def releases(repo):
    rels = [r for r in api("/repos/%s/releases?per_page=30" % repo) if not r.get("draft")]
    rels.sort(key=lambda r: r.get("published_at") or r.get("created_at") or "", reverse=True)
    return rels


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


def build_entry(s, rel, existing, suffix, label, channel):
    asset = pick_asset(rel.get("assets", []), s.get("asset_regex"))
    if not asset:
        return None
    sid = s["id"] + suffix
    tag = rel["tag_name"]
    prev = existing.get(sid)
    if prev and prev.get("version") == tag and prev.get("checksum"):
        checksum = prev["checksum"]
    else:
        checksum = sha256_url(asset["browser_download_url"])
    return {
        "id": sid,
        "name": s["name"] + label,
        "filename": s.get("filename") or asset["name"],
        "url": asset["browser_download_url"],
        "description": s.get("description", ""),
        "version": tag,
        "last_update": (rel.get("published_at") or "")[:10],
        "category": s.get("category", ""),
        "channel": channel,
        "checksum": checksum,
        "author": s.get("author", ""),
        "details_url": "https://github.com/%s" % s["repo"],
        "source": "https://github.com/%s/releases" % s["repo"],
    }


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
            rels = releases(s["repo"])
            if not rels:
                raise RuntimeError("no releases")
            stable = next((r for r in rels if not r.get("prerelease")), None)
            pre = next((r for r in rels if r.get("prerelease")), None)
            entries = []
            if stable:
                e = build_entry(s, stable, existing, "", "", "stable")
                if e:
                    entries.append(e)
                if pre and (pre.get("published_at") or "") > (stable.get("published_at") or ""):
                    ep = build_entry(s, pre, existing, "-pre", " (Prerelease)", "prerelease")
                    if ep:
                        entries.append(ep)
            elif pre:
                e = build_entry(s, pre, existing, "", "", "prerelease")
                if e:
                    entries.append(e)
            if not entries:
                raise RuntimeError("no matching .elf asset")
            payloads.extend(entries)
        except Exception as e:
            errors.append("%s: %s" % (sid, e))
            for k in (sid, sid + "-pre"):
                if k in existing:
                    payloads.append(existing[k])

    if not payloads:
        print("ERROR: no payloads resolved: " + "; ".join(errors), file=sys.stderr)
        sys.exit(1)

    OUT.write_text(json.dumps({"name": "ps5-payloads", "payloads": payloads}, indent=2) + "\n")
    if errors:
        print("WARN: " + "; ".join(errors), file=sys.stderr)
    print("wrote %s with %d payloads" % (OUT.name, len(payloads)))


if __name__ == "__main__":
    main()
