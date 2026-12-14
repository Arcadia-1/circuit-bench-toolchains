"""Offline log and input fixtures. Do not invoke a simulator."""

import unittest

from probe import CASES, deck, inspect

INFINITE = (
    "Instance: dtest Model: probe Pd=inf W at Vd=-5 V has exceeded Pd_max=1e+99 W\n"
)
REVERSE = "Instance: dtest Model: probe Vd=-6 V has exceeded Bv_max=5.5 V\n"
POWER = "Instance: dtest Model: probe Pd=0.00055 W at Vd=0.55 V has exceeded Pd_max=1e-06 W\n"


class TestProbe(unittest.TestCase):
    def test_stock_and_candidate(self):
        healthy = "OPERATING_POINT -5 5e-12\n"
        self.assertFalse(inspect("reverse", "stock", healthy + INFINITE)["errors"])
        self.assertTrue(inspect("reverse", "candidate", healthy + INFINITE)["errors"])
        self.assertTrue(inspect("zero", "stock", healthy)["errors"])
        self.assertFalse(inspect("zero", "candidate", healthy)["errors"])
        self.assertTrue(inspect("zero", "candidate", "")["errors"])

    def test_voltage_warnings(self):
        point = "OPERATING_POINT -6 6e-12\n"
        self.assertFalse(
            inspect("reverse_limit", "candidate", point + REVERSE)["errors"]
        )
        self.assertTrue(inspect("reverse_limit", "candidate", point)["errors"])
        self.assertTrue(
            inspect("reverse_limit", "candidate", point + REVERSE + INFINITE)["errors"]
        )

    def test_terminal_power(self):
        point = "OPERATING_POINT 0.55 -0.001\n"
        self.assertFalse(inspect("power", "candidate", point + POWER)["errors"])
        self.assertFalse(inspect("series_power", "stock", point + POWER)["errors"])
        for warning in ("", INFINITE, POWER.replace("0.00055", "0.00045")):
            self.assertTrue(
                inspect("series_power", "candidate", point + warning)["errors"]
            )

    def test_decks(self):
        for name in CASES:
            text = deck(name)
            self.assertIn(".option warn=1", text)
            self.assertEqual(text.count(".model"), 1)
            self.assertNotIn(".include", text)
            self.assertIn("echo OPERATING_POINT $&v(a) $&i(vtest)", text)


if __name__ == "__main__":
    unittest.main()
