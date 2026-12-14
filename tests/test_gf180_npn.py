"""Static checks against the pinned GF180D Magic directory."""

import hashlib
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "docker"))
from gf180_npn import (
    CANDIDATE,
    CIF,
    EXT,
    MODELS,
    ORIGINAL,
    TOP,
    WELL,
    patch_cifin,
    patch_extract,
    prepare,
)


@unittest.skipUnless(
    "NPN_MAGIC" in os.environ, "set NPN_MAGIC to the GF180D Magic directory"
)
class TestCandidate(unittest.TestCase):
    def setUp(self):
        self.magic = Path(os.environ["NPN_MAGIC"])
        self.original = {name: (self.magic / name).read_bytes() for name in ORIGINAL}

    def test_two_installed_fragments_only(self):
        with TemporaryDirectory() as d:
            output = Path(d) / "overlay"
            self.assertEqual(prepare(self.magic), prepare(self.magic, output))
            self.assertEqual({f.name for f in output.iterdir()}, {CIF, EXT})
            for name, sha in CANDIDATE.items():
                self.assertEqual(
                    hashlib.sha256((output / name).read_bytes()).hexdigest(), sha
                )
            for name, raw in self.original.items():
                self.assertEqual((self.magic / name).read_bytes(), raw)
            with self.assertRaises(FileExistsError):
                prepare(self.magic, output)

    def test_reversible_delta(self):
        result = prepare(self.magic)
        cif = result[CIF].decode()
        ext = result[EXT].decode()
        self.assertEqual(cif.count(WELL), 1)
        self.assertEqual(cif.count(" and-not npnid"), 1)
        self.assertEqual(ext.count(" npn *ndiff nwell space/w error "), len(MODELS))
        self.assertEqual(
            cif.replace(WELL, "").replace("\n and-not npnid", "").encode(),
            self.original[CIF],
        )
        self.assertEqual(
            ext.replace(
                " npn *ndiff nwell space/w error ", " npn *ndiff dnwell space/w error "
            ).encode(),
            self.original[EXT],
        )

    def test_reject_each_input_drift_before_output(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            for key in (TOP, CIF, EXT):
                for name, raw in self.original.items():
                    (root / name).write_bytes(raw + (b" " if name == key else b""))
                with self.assertRaisesRegex(ValueError, key):
                    prepare(root, root / "changed")
                self.assertFalse((root / "changed").exists())

    def test_reject_double_patch(self):
        for name, transform in ((CIF, patch_cifin), (EXT, patch_extract)):
            with self.assertRaises(ValueError):
                transform(transform(self.original[name].decode()))


if __name__ == "__main__":
    unittest.main()
