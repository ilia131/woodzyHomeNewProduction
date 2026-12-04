import json
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from django.conf import settings

from .base import GatewayRejected, GatewayUnavailable, PaymentAdapter, PaymentRedirect, Verification


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, file, code, message, headers, new_url):
        return None


class Zibal(PaymentAdapter):
    def configured(self):
        base = urlsplit(settings.ZIBAL_BASE_URL)
        callback = urlsplit(settings.ZIBAL_CALLBACK_URL)
        return (
            settings.ZIBAL_ENABLED and bool(settings.ZIBAL_MERCHANT_ID.strip())
            and (settings.DEBUG or settings.ZIBAL_MERCHANT_ID.strip().lower() != "zibal")
            and base.scheme == "https" and base.netloc in {"gateway.zibal.ir", "gateway.zibal.io"}
            and base.path in {"", "/"} and not base.query and not base.fragment
            and callback.scheme == "https" and bool(callback.hostname)
            and callback.path == "/api/v1/payments/zibal/callback/"
            and not callback.query and not callback.fragment
        )

    def post(self, action, payload):
        request = Request(
            f"{settings.ZIBAL_BASE_URL.rstrip('/')}/v1/{action}",
            data=json.dumps({"merchant": settings.ZIBAL_MERCHANT_ID, **payload}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with build_opener(NoRedirect).open(request, timeout=settings.ZIBAL_TIMEOUT) as response:
                data = json.loads(response.read(65537))
        except (URLError, OSError, UnicodeError, ValueError) as error:
            raise GatewayUnavailable from error
        if not isinstance(data, dict) or type(data.get("result")) is not int:
            raise GatewayUnavailable
        return data

    def create_payment(self, payment):
        result = self.post("request", {
            "amount": payment.amount * 10,
            "callbackUrl": settings.ZIBAL_CALLBACK_URL,
            "description": f"سفارش {payment.order.number}",
        })
        if result["result"] != 100:
            raise GatewayRejected(result["result"])
        track_id = result.get("trackId")
        if type(track_id) is not int or not 0 < track_id < 2**63:
            raise GatewayUnavailable
        return PaymentRedirect(str(track_id), f"{settings.ZIBAL_BASE_URL.rstrip('/')}/start/{track_id}")

    def verify_payment(self, payment):
        result = self.post("verify", {"trackId": int(payment.provider_reference)})
        amount = result.get("amount")
        reference = result.get("refNumber")
        transaction = str(reference) if type(reference) in (int, str) and len(str(reference)) <= 64 else ""
        return Verification(result["result"], amount if type(amount) is int else None,
                            transaction, result["result"] in (100, 201) and result.get("status") == 1)
