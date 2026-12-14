"""Synthetic records only. No tool or PDK is needed."""

import unittest

from sg13_emitter import check

DECK = """* m=3 technology: ihp-sg13g2
.subckt probe c b s e
X0 c b ei s npn13g2 we=70n le=0.9u
C0 ei e 1f
R0 ei n 0.8
R1 n e 1.1
.ends
"""


class TestEmitter(unittest.TestCase):
    def test_distributed_resistance(self):
        self.assertIn("npn13g2", check(DECK, "npn13g2", 3))

    def test_open(self):
        deck = DECK.replace("R1", "C1")
        check(deck, "npn13g2", 3, True)
        with self.assertRaises(ValueError):
            check(deck, "npn13g2", 3)
        with self.assertRaises(ValueError):
            check(DECK, "npn13g2", 3, True)

    def test_magic_floating_annotation_on_open_pad(self):
        for mode in (1, 3):
            net = DECK.replace("m=3", f"m={mode}").replace(
                "R1 n e 1.1", "C1 n s 0.2f ; **FLOATING"
            )
            check(net, "npn13g2", mode, expect_open=True)
            for bad in (
                "-0.2f ; **FLOATING",
                "0.2f ; other",
                "0.2f ; **FLOATING extra",
            ):
                with self.assertRaises(ValueError):
                    check(net.replace("0.2f ; **FLOATING", bad), "npn13g2", mode, True)
            with self.assertRaises(ValueError):
                check(net.replace(".ends", "R2 n e 1.1\n.ends"), "npn13g2", mode, True)
            with self.assertRaises(ValueError):
                check(net.replace("C1", "R1"), "npn13g2", mode, True)
            with self.assertRaises(ValueError):
                check(net.replace(".ends", "R2 n e 1.1\n.ends"), "npn13g2", mode)

    def test_variant_geometry(self):
        for model, width in (("npn13g2v", "0.12u"), ("npn13g2l", "70n")):
            for mode in (1, 3):
                deck = DECK.replace("m=3", f"m={mode}").replace(
                    "npn13g2 we=70n le=0.9u", f"{model} we={width} le=1u"
                )
                with self.subTest(model=model, mode=mode):
                    self.assertIn(model, check(deck, model, mode))
                    with self.assertRaises(ValueError):
                        check(deck.replace("le=1u", "le=2.5u"), model, mode)
                    with self.assertRaises(ValueError):
                        check(deck, "npn13g2", mode)

    def test_wrong_decks(self):
        for old, new in (
            ("m=3", "m=1"),
            ("n e", "n b"),
            ("c b ei", "b c ei"),
            ("70n", "80n"),
            ("1f", "-1f"),
            ("1f", "NaN"),
            (".ends", "R2 b s 0\n.ends"),
            ("c b s e", "c b s s"),
        ):
            with self.subTest(new=new), self.assertRaises(ValueError):
                check(DECK.replace(old, new), "npn13g2", 3)


if __name__ == "__main__":
    unittest.main()
