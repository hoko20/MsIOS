#!/usr/bin/env python3
"""Write build/sdk-bundle/{SDK,SDK26}Resource.plist without the bundled SDK source.

08-sdk.sh needs DylixResources/SDK (the ~222 MB iOS 16.4 SDK) as input. That
directory is git-ignored and is not redistributed with this source tree, so CI
cannot produce SDK.zip. The Xcode build only needs the two manifests (SDK.zip is
looked up at runtime and is not in any build phase), therefore this script writes
them directly.

The 16.4 digest is a documented placeholder: with no bundled SDK.zip the in-app
"iOS 16.4 SDK" option reports a validation error until a real
DylixResources/SDK is supplied and 08-sdk.sh is run. The 26.0 entry keeps the
pinned digest from DownloadResources.json (that SDK is downloaded in-app).
"""
import hashlib
import plistlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "build" / "sdk-bundle"
SDK26_SHA = "3671d08c6cc54298517126494b38dab4829fd8235ba240ba913d74a17f71def7"
SDK16_PLACEHOLDER = hashlib.sha256(b"dylix-sdk16.4-not-bundled").hexdigest()


def write(path: Path, version: str, digest: str) -> None:
    path.write_bytes(plistlib.dumps({"version": version, "sha256": digest},
                                    fmt=plistlib.FMT_XML, sort_keys=True))
    print(f"OK   {path.relative_to(ROOT)} version={version} sha256={digest}")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    write(OUT / "SDKResource.plist", "16.4", SDK16_PLACEHOLDER)
    write(OUT / "SDK26Resource.plist", "26.0", SDK26_SHA)


if __name__ == "__main__":
    main()