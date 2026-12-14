"""Static checks against the pinned GF180D Magic directory."""

import hashlib
import os
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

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


class TestSelectors(unittest.TestCase):
    """Exercise the patch scope even on a host without installed technology."""

    def test_collectors_only(self):
        rows = [
            f" device msubcircuit {model} npn *ndiff dnwell space/w error a1>1.0"
            for model in sorted(MODELS)
        ]
        other = " device msubcircuit pnp_control pnp *pdiff dnwell space/w error a1>1.0"
        src = "\n".join([other, *rows])
        result = patch_extract(src).splitlines()
        self.assertEqual(len(result), 7)
        self.assertEqual(result[0], other)
        self.assertEqual(result[1:], [s.replace("dnwell", "nwell") for s in rows])
        for bad in (src + "\n" + rows[0], src.replace(rows[-1], ""), "\n".join(result)):
            with self.assertRaises(ValueError):
                patch_extract(bad)

    def test_require_npn_marker_mapping(self):
        src = """ calma PWELL 204 0
 calma DNWELL 12 0
 calma BJTDRC 127 5
 calma BJTDEF 118 5
 layer nbase NWELL,NWELLTXT
 and BJTDEF,BJTDRC
"""
        self.assertIn(WELL, patch_cifin(src))
        for bad in (src.replace("118 5", "118 0"), src + src, patch_cifin(src)):
            with self.assertRaises(ValueError):
                patch_cifin(bad)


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
