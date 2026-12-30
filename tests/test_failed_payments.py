"""Why a payment failed: what the buyer and the owner read about it."""

from datetime import timedelta

import pytest
from test_payu import fake, payu, payu_shop, start_payment  # noqa: F401

LIMIT = ("You have reached credit card load limit. Please use other payment "
         "options to continue.")
KEY = "9d2b7c4e1f0a8b6c3d5e7f9a1b2c4d6e8f0a"


def fail(shop, fake, step, **details):  # noqa: F811
    """PayU records that the payment of this step failed."""
    txnid = step.rsplit("/", 1)[1]
    fake.settle(txnid, "499.00", "failure", "failed")
    fake.payments[txnid] |= details


@pytest.mark.parametrize("details, reason", [
    # The sample of docs.payu.in/docs/verify_payment_api.
    ({"error_code": "E4936", "field9": LIMIT,
      "error_Message": "Bank was unable to authenticate."}, LIMIT),
    ({"field9": "", "error_Message": " Bank was  unable to authenticate."},
     "Bank was unable to authenticate."),
    ({"field9": "TXNFAIL", "error_Message": "NO ERROR"}, ""),
    ({"field9": "Transaction Completed Successfully | 00"}, ""),
    ({"field9": "Transaction is unsuccessful"}, "Transaction is unsuccessful"),
    ({"field9": "Payment of asha@upi was declined"}, ""),
    ({"field9": "Declined for 9876543210 today"}, ""),
    ({"field9": "very long " * 30}, ""),
    ({"field9": None, "error_Message": 7}, ""),
    ({}, ""),
])
def test_the_reason_in_payus_answer(fake, details, reason):  # noqa: F811
    fail(None, fake, "/payu/pay/T1", **details)
    payment = payu(fake).fetch("T1")
    assert (payment.status, payment.reason) == ("failed", reason)


def test_a_paid_payment_has_no_reason(fake):  # noqa: F811
    fake.settle("T1", "499.00")
    fake.payments["T1"]["field9"] = LIMIT
    assert payu(fake).fetch("T1").reason == ""


def test_the_buyer_reads_why_and_what_to_try(payu_shop, fake):  # noqa: F811
    order, step = start_payment(payu_shop)
    fail(payu_shop, fake, step, field9="Bank says <b>no</b>")
    page = payu_shop.page(order)
    assert "The payment company says" not in page and "<b>no" not in page
    assert "Another UPI app" in page
    fake.payments[step.rsplit("/", 1)[1]]["field9"] = LIMIT
    assert f"The payment company says: “{LIMIT}”" in payu_shop.page(order)

    # A new try has not failed yet.
    payu_shop.client.post(f"{order}/pay")
    assert LIMIT not in payu_shop.page(order)


def test_the_owner_sees_what_costs_sales(
    payu_shop, fake, monkeypatch,  # noqa: F811
):
    payu_shop.app.config["OWNER_KEY"] = KEY
    stats = f"/owner/stats?key={KEY}"
    assert "did not go through" not in payu_shop.page(stats)

    order, step = start_payment(payu_shop)
    fail(payu_shop, fake, step, field9=LIMIT)
    payu_shop.page(order)
    payu_shop.now += timedelta(minutes=1)
    step = payu_shop.client.post(f"{order}/pay").location
    fail(payu_shop, fake, step)
    payu_shop.page(order)
    step = payu_shop.client.post(f"{order}/pay").location
    fake.settle(step.rsplit("/", 1)[1], "499.00")
    assert "Payment received" in payu_shop.page(order)

    page = payu_shop.page(stats)
    table = page.split('id="failures-title"')[1].split("</table>")[0]
    row = '</th><td class="number">1</td><td class="number">1</td>'
    assert LIMIT + row in table and "No reason given" + row in table

    page = payu_shop.page(
        f"/owner/orders?key={KEY}&order={payu_shop.saved(order).code}")
    assert page.count("Did not go through") == 2 and LIMIT in page
