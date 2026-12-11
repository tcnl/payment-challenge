import subprocess
import sys
import unittest
from pathlib import Path

from reconcile import find_unsettled, merchant_fee_cents


def payment(payment_id, amount_cents):
    return {"payment_id": payment_id, "amount_cents": amount_cents}


class ReconciliationTests(unittest.TestCase):
    def test_matches_require_both_id_and_amount(self):
        payments = [payment("exact", 100), payment("missing", 200), payment("wrong", 300)]
        settlements = [payment("exact", 100), payment("wrong", 301), payment("other", 200)]
        self.assertEqual(find_unsettled(payments, settlements), ["missing", "wrong"])

    def test_any_exact_match_settles_repeated_payments(self):
        payments = [payment("a", 100), payment("a", 200), payment("a", 100)]
        settlements = [payment("a", 99), payment("a", 100), payment("a", 100)]
        self.assertEqual(find_unsettled(payments, settlements), ["a"])

    def test_preserves_unsettled_order_and_duplicates(self):
        payments = [payment("z", 100), payment("a", 200), payment("z", 100)]
        self.assertEqual(find_unsettled(payments, [payment("z", 99)]), ["z", "a", "z"])

    def test_empty_inputs(self):
        self.assertEqual(find_unsettled([], []), [])
        self.assertEqual(find_unsettled([], [payment("a", 100)]), [])
        self.assertEqual(find_unsettled([payment("a", 100)], []), ["a"])


class MerchantFeeTests(unittest.TestCase):
    def test_half_cent_ties_round_up(self):
        for amount, rate, expected in [(250, "1", 3), (50, "1", 1),
                                       (1025, "2", 21), (4500, "0.5", 23)]:
            with self.subTest(amount=amount, rate=rate):
                self.assertEqual(merchant_fee_cents(amount, rate), expected)

    def test_decimal_rates(self):
        for amount, rate, expected in [(3000, "1.15", 35), (5500, "0.7", 39),
                                       (1005, "2.9", 29), (12345, "3.49", 431)]:
            with self.subTest(amount=amount, rate=rate):
                self.assertEqual(merchant_fee_cents(amount, rate), expected)

    def test_rounding_boundaries_and_zero(self):
        for amount, rate, expected in [(249, "1", 2), (251, "1", 3),
                                       (0, "2.9", 0), (1000, "0", 0)]:
            with self.subTest(amount=amount, rate=rate):
                actual = merchant_fee_cents(amount, rate)
                self.assertIs(type(actual), int)
                self.assertEqual(actual, expected)


class CommandLineTests(unittest.TestCase):
    def test_example_output(self):
        result = subprocess.run(
            [sys.executable, str(Path(__file__).with_name("reconcile.py"))],
            capture_output=True, text=True, timeout=5, check=True,
        )
        self.assertEqual(result.stdout.splitlines(), [
            "unsettled: ['p2', 'p3']",
            "fee on 250 cents at 1%: 3",
        ])
        self.assertEqual(result.stderr, "")


if __name__ == "__main__":
    unittest.main()
