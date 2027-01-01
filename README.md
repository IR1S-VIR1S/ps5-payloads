# ps5-payloads

Payload Manager repository for PS5 homebrew. The manifest is auto-synced from upstream releases.

Add this URL in your Payload Manager:

```
https://raw.githubusercontent.com/IR1S-VIR1S/ps5-payloads/main/repo.json
```

## Payloads

- **elnino-autoloader**: offline WebKit autoloader installer (PS5 14.00-14.42), mirrored from `eymenhuda/elnino-autoloader`.

## How it stays current

`.github/workflows/sync-repo-json.yml` reads the upstream latest release every 6 hours (and on manual dispatch), rebuilds `repo.json` with the current version, date, and sha256, and commits it to `main` if anything changed. The URL above always serves the newest manifest.
