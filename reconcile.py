"""Nightly reconciliation between our payments and the payment processor's settlement file.

Rules (from the finance team):
1. A payment is settled when the processor's file has a line with the same payment id AND the same amount.
   A line with the same id but a different amount is a mismatch: the payment is still unsettled.
2. The merchant fee is amount x rate / 100, in whole cents, rounded half up (0.5 cent goes up).
   Rates come from the merchant contract as text, for example "2.9".
"""

from decimal import Decimal, ROUND_HALF_UP


def find_unsettled(payments, settlements):
    """Ids of the payments with no matching settlement, in the order of `payments`.

    payments and settlements are lists of dicts: {"payment_id": str, "amount_cents": int}.
    """
    settled_pairs = {(s["payment_id"], s["amount_cents"]) for s in settlements}
    return [
        p["payment_id"]
        for p in payments
        if (p["payment_id"], p["amount_cents"]) not in settled_pairs
    ]


def merchant_fee_cents(amount_cents, rate_percent):
    """Fee in whole cents for one payment. rate_percent is text, for example "2.9"."""
    fee = Decimal(amount_cents) * Decimal(rate_percent) / 100
    return int(fee.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


if __name__ == "__main__":
    payments = [{"payment_id": "p1", "amount_cents": 1000}, {"payment_id": "p2", "amount_cents": 2500},
                {"payment_id": "p3", "amount_cents": 700}]
    settlements = [{"payment_id": "p1", "amount_cents": 1000}, {"payment_id": "p2", "amount_cents": 2400}]
    print("unsettled:", find_unsettled(payments, settlements))
    print("fee on 250 cents at 1%:", merchant_fee_cents(250, "1"))
