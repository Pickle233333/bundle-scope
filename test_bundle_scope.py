import io
import json
import tempfile
import unittest
import warnings
import zipfile
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

from bundle_scope import compare, main


class BundleTests(unittest.TestCase):
    def setUp(self):
        sandbox = tempfile.TemporaryDirectory()
        self.addCleanup(sandbox.cleanup)
        self.root = Path(sandbox.name)

    def pack(self, stem, entries, mode=zipfile.ZIP_STORED):
        path = self.root / stem
        with zipfile.ZipFile(path, "w", compression=mode) as z:
            for name, data in entries:
                z.writestr(name, data)
        return path

    def test_total_includes_container(self):
        old = self.pack("a.ipa", [("gone.bin", b"xxx")])
        new = self.pack("b.ipa", [("Payload/音.mp3", b"123456"), ("docs/", b"")])
        r = compare(old, new)
        self.assertEqual(sum(r["groups"].values()), r["growth"])
        self.assertEqual(r["groups"]["audio"], 6)
        self.assertEqual([x["status"] for x in r["changes"]], ["added", "removed"])

    def test_same_size_change(self):
        a = self.pack("a", [("x", b"ab")])
        b = self.pack("b", [("x", b"ba")])
        self.assertEqual(compare(a, b)["changes"][0]["status"], "changed")

    def test_repacked(self):
        files = [("classes.dex", b"ab" * 500)]
        a = self.pack("a.apk", files)
        b = self.pack("b.apk", files, zipfile.ZIP_DEFLATED)
        self.assertEqual(compare(a, b)["changes"][0]["status"], "repacked")
        self.assertLess(compare(a, b)["growth"], 0)

    def test_duplicate_is_ambiguous(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            a = self.pack("dup", [("x", b""), ("x", b"")])
        with self.assertRaises(ValueError):
            compare(a, a)

    def test_bad_file(self):
        a = self.root / "broken"
        a.write_bytes(b"not an archive")
        with redirect_stderr(io.StringIO()):
            self.assertEqual(main([str(a), str(a)]), 2)

    def test_cli_thresholds(self):
        a = self.pack("a", [("x", b"1")])
        b = self.pack("b", [("x", b"12")])
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(main([str(a), str(b), "--max-growth", "0", "--json"]), 1)
            self.assertEqual(json.loads(out.getvalue())["violations"][0]["actual"], 1)
            self.assertEqual(main([str(a), str(b), "--max-growth", "1"]), 0)
            self.assertEqual(main([str(a), str(b), "--max-size", "1"]), 1)
