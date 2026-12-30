// PAYMENT_MODE=payu: sends the form to PayU at once, so nobody has to press
// the button. Without JavaScript the button does the same.

const payuForm = document.getElementById("payu-form");
if (payuForm) payuForm.submit();
