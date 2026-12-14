from decimal import Decimal

HOME_VISIT_FEE = Decimal("400.00")


def calculate_amount(vaccine_type, qty, home=False):
    """Return the booking total using decimal arithmetic throughout."""
    qty = int(qty)
    if vaccine_type == 1:
        vaccine_total = Decimal("900.00") * qty
    elif vaccine_type == 2:
        vaccine_total = Decimal("1500.00") + Decimal("1200.00") * (qty - 1)
    elif vaccine_type == 3:
        vaccine_total = Decimal("2500.00") * qty
        if qty >= 3:
            vaccine_total *= Decimal("0.90")
    else:
        raise ValueError("Unknown vaccine type.")
    if home:
        vaccine_total += HOME_VISIT_FEE
    return vaccine_total.quantize(Decimal("0.01"))
