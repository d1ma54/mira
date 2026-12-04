"""Download vendor models into models/vendor/ (not stored in the repository)."""
import io
import sys
import urllib.request
import zipfile
from pathlib import Path

VENDOR = Path(__file__).resolve().parent / "models" / "vendor"
MODELS = {"opa197": ("https://www.ti.com/lit/zip/sboma34", "OPAx197.LIB")}

for name, (url, main) in MODELS.items():
    dest = VENDOR / name
    if (dest / main).exists():
        print(f"{name}: present")
        continue
    try:
        data = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
        zipfile.ZipFile(io.BytesIO(data)).extractall(dest)
        print(f"{name}: downloaded")
    except Exception as e:
        print(f"{name}: download failed ({e}). Get it from {url} and unpack to {dest}", file=sys.stderr)
        sys.exit(1)
