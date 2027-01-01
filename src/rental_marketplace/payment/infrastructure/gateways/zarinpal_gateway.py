import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from rental_marketplace.payment.application.dto.gateway_result import (
    GatewayResultStatus,
    GatewayTimeout,
    GatewayUnavailable,
    PaymentRequestResult,
    PaymentRequestStatus,
    PaymentVerificationResult,
)


class ZarinpalGateway:
    name = "zarinpal"

    def __init__(
        self,
        merchant_id: str,
        sandbox: bool,
        timeout: int,
    ):
        if not merchant_id.strip():
            raise ValueError("Zarinpal merchant ID is required.")
        self.merchant_id = merchant_id
        self.timeout = timeout
        self.base_url = (
            "https://sandbox.zarinpal.com"
            if sandbox
            else "https://api.zarinpal.com"
        )
        self.redirect_base = (
            "https://sandbox.zarinpal.com/pg/StartPay/"
            if sandbox
            else "https://www.zarinpal.com/pg/StartPay/"
        )

    def request_payment(
        self,
        payment_id: str,
        amount: int,
        currency: str,
        idempotency_key: str,
        callback_url: str,
    ) -> PaymentRequestResult:
        payload = {
            "merchant_id": self.merchant_id,
            "amount": amount,
            "currency": currency,
            "currency": currency,
            "callback_url": callback_url,
            "description": f"RentingProduct payment {payment_id}",
            "metadata": {"order_id": payment_id, "idempotency_key": idempotency_key},
        }
        response = self._post("/pg/v4/payment/request.json", payload)
        data = response.get("data", {})
        if data.get("code") == 100 and data.get("authority"):
            authority = str(data["authority"])
            return PaymentRequestResult(
                PaymentRequestStatus.ACCEPTED,
                authority,
                self.redirect_base + authority,
            )
        if response.get("errors"):
            return PaymentRequestResult(PaymentRequestStatus.FAILED)
        raise GatewayUnavailable("Zarinpal request response was invalid.")

    def verify_payment(
        self, authority: str, amount: int, currency: str
    ) -> PaymentVerificationResult:
        response = self._post(
            "/pg/v4/payment/verify.json",
            {
                "merchant_id": self.merchant_id,
                "authority": authority,
                "amount": amount,
                "currency": currency,
            },
        )
        data = response.get("data", {})
        code = data.get("code")
        if code in (100, 101):
            return PaymentVerificationResult(
                GatewayResultStatus.SUCCEEDED,
                authority,
                amount,
                str(data.get("ref_id", "")),
            )
        if response.get("errors") or isinstance(code, int):
            return PaymentVerificationResult(
                GatewayResultStatus.FAILED, authority, amount
            )
        raise GatewayUnavailable("Zarinpal verification response was invalid.")

    def get_payment_status(
        self, authority: str, amount: int, currency: str
    ) -> PaymentVerificationResult:
        return self.verify_payment(authority, amount, currency)

    def get_request_status(self, idempotency_key: str) -> PaymentRequestResult:
        # Zarinpal does not expose lookup by our idempotency key; unknown requests need manual reconciliation.
        return PaymentRequestResult(PaymentRequestStatus.UNKNOWN)

    def _post(self, path: str, payload: dict) -> dict:
        request = Request(
            self.base_url + path,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                parsed = json.loads(response.read().decode("utf-8"))
        except (TimeoutError, URLError) as error:
            raise GatewayTimeout("Zarinpal request outcome is unknown.") from error
        except HTTPError as error:
            try:
                parsed = json.loads(error.read().decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as parse_error:
                raise GatewayUnavailable("Zarinpal returned an invalid response.") from parse_error
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise GatewayUnavailable("Zarinpal returned an invalid response.") from error
        if not isinstance(parsed, dict):
            raise GatewayUnavailable("Zarinpal returned an invalid response.")
        return parsed
