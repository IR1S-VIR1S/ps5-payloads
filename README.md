# ps5-payloads

Payload Manager repository for PS5 homebrew. The manifest is auto-synced from upstream releases.

Add this URL in your Payload Manager:

```
https://github.com/IR1S-VIR1S/ps5-payloads/releases/latest/download/repo.json
```

## Payloads

- **elnino-autoloader**: offline WebKit autoloader installer (PS5 14.00-14.42), mirrored from `eymenhuda/elnino-autoloader`.

## How it stays current

`.github/workflows/sync-repo-json.yml` reads the upstream latest release every 6 hours (and on manual dispatch), rebuilds `repo.json` with the current version, date, and sha256, and republishes it to the `repo` release. The Payload Manager URL above always resolves to the newest manifest.
