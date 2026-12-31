"""Build two synthetic fixtures and print a reproducible release report."""
import sys
import tempfile
import zipfile
from pathlib import Path

import bundle_scope


def write(path, items):
    with zipfile.ZipFile(path, "w") as bundle:
        for key, size in items.items():
            bundle.writestr("Payload/Demo.app/" + key, bytes(size))


with tempfile.TemporaryDirectory() as directory:
    a, b = Path(directory) / "a.ipa", Path(directory) / "b.ipa"
    write(a, {"lesson.db": 8192, "logo.png": 4096, "old.ttf": 3000})
    write(b, {"lesson.db": 16384, "logo.png": 3072, "voice.mp3": 32768})
    raise SystemExit(bundle_scope.main([str(a), str(b), "--max-growth", "40000",*sys.argv[1:]]))
