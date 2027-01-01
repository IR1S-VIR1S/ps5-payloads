# ps5-payloads

Payload Manager repository for PS5 homebrew. The manifest is auto-synced from the latest GitHub release of each upstream project.

Add this URL in your Payload Manager:

```
https://raw.githubusercontent.com/IR1S-VIR1S/ps5-payloads/main/repo.json
```

## Payloads

| Payload | Category | Upstream |
| --- | --- | --- |
| El Nino Autoloader | Autoloader | eymenhuda/elnino-autoloader |
| Garlic Save Manager | Save Manager | earthonion/garlic-savemgr |
| kstuff-ng (14.xx) | Kernel Patch | Fenix46/kstuff-ng-14.xx |
| PS5 FG-NG | Payload | Swordpdf/ps5-fgng |
| PS5 Account Activator (AIO) | Activator | Epinorr/ps5-account-activator |
| kstuff-ng-p2k | Kernel Exploit | Pharaoh2k/kstuff-ng-p2k |

Only the latest release of each project is listed.

## How it stays current

`.github/workflows/sync-repo-json.yml` runs every 6 hours (and on manual dispatch). It calls `scripts/build_repo_json.py`, which reads `sources.json`, resolves the latest release of each repo, picks its `.elf` asset, records the pinned URL, version, date and sha256, and commits `repo.json` to `main` when anything changes. The URL above always serves the newest manifest.

## Adding a payload

Append an entry to `sources.json` with `id`, `name`, `repo` (owner/name), `category`, `description`, `author`, and optionally `asset_regex` when a repo ships more than one `.elf`. The next sync picks it up.
