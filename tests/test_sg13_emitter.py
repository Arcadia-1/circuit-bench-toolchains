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

    def test_wrong_decks(self):
        for old, new in (("m=3", "m=1"), ("n e", "n b"), ("c b ei", "b c ei"),
                         ("70n", "80n"), ("1f", "-1f"), ("1f", "NaN"),
                         (".ends", "R2 b s 0\n.ends"), ("c b s e", "c b s s")):
            with self.subTest(new=new), self.assertRaises(ValueError):
                check(DECK.replace(old, new), "npn13g2", 3)


if __name__ == "__main__":
    unittest.main()
