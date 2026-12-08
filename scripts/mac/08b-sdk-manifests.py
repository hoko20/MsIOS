#!/usr/bin/env python3
"""Prepare build/sdk-bundle/ for the Xcode build without the local Apple SDK.

08-sdk.sh needs DylixResources/SDK (the ~222 MB iOS 16.4 SDK) as input. That
directory is git-ignored and is not redistributed with this source tree, so a
clean checkout cannot produce SDK.zip. This script therefore:

  * writes SDKResource.plist / SDK26Resource.plist (the digests the app checks);
  * fetches the pinned iOS 26.0 SDK archive from DownloadResources.json into
    build/sdk-bundle/SDK26.zip and verifies its SHA-256.

SDK.zip (iOS 16.4) is intentionally not produced and is no longer a bundle
resource: supply DylixResources/SDK and run scripts/mac/08-sdk.sh locally to get
it. In this tree the 16.4 manifest carries a documented placeholder digest, so
the in-app "iOS 16.4 SDK" option reports "not installed" instead of pretending
to be usable. The 26.0 archive is optional too - if the download fails the build
still succeeds and the app can fetch that SDK from its install-tools screen.
"""
import hashlib
import json
import plistlib
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "build" / "sdk-bundle"
MANIFEST = ROOT / "DylixResources" / "DownloadResources.json"
SDK16_PLACEHOLDER = hashlib.sha256(b"dylix-sdk16.4-not-bundled").hexdigest()


def write_plist(path: Path, version: str, digest: str) -> None:
    path.write_bytes(plistlib.dumps({"version": version, "sha256": digest},
                                    fmt=plistlib.FMT_XML, sort_keys=True))
    print(f"OK   {path.relative_to(ROOT)} version={version} sha256={digest}")


def pinned_sdk26() -> dict:
    entries = json.loads(MANIFEST.read_text(encoding="utf-8"))
    return next(item for item in entries if item["id"] == "sdk26")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fetch_sdk26(entry: dict) -> bool:
    """Download SDK26.zip next to the manifests; return True when it is usable."""
    target = OUT / "SDK26.zip"
    if target.is_file() and sha256(target) == entry["sha256"]:
        print(f"OK   {target.relative_to(ROOT)} already present ({target.stat().st_size} bytes)")
        return True

    print(f"GET  {entry['url']} -> {target.relative_to(ROOT)}")
    try:
        with urllib.request.urlopen(entry["url"], timeout=180) as response, target.open("wb") as out:
            while True:
                chunk = response.read(1 << 20)
                if not chunk:
                    break
                out.write(chunk)
    except Exception as error:  # network/HTTP failure must not fail the build
        print(f"WARN could not download the iOS 26.0 SDK ({error}); "
              "the IPA will offer the in-app download instead")
        target.unlink(missing_ok=True)
        return False

    actual = sha256(target)
    if actual != entry["sha256"]:
        print(f"WARN {target.relative_to(ROOT)} digest mismatch: {actual} != {entry['sha256']}")
        target.unlink(missing_ok=True)
        return False
    print(f"OK   {target.relative_to(ROOT)} ({target.stat().st_size} bytes, sha256 verified)")
    return True


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    entry = pinned_sdk26()
    write_plist(OUT / "SDKResource.plist", "16.4", SDK16_PLACEHOLDER)
    write_plist(OUT / "SDK26Resource.plist", "26.0", entry["sha256"])
    fetch_sdk26(entry)
    return 0


if __name__ == "__main__":
    sys.exit(main())