import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from django.conf import settings


class ZarinPalError(Exception):
    def __init__(self, message, code=None):
        super().__init__(message)
        self.code = code


def _post_json(path, payload, timeout=15):
    url = f"{settings.ZARINPAL_BASE_URL}{path}"
    body = json.dumps(payload).encode("utf-8")
    req = Request(
        url,
        data=body,
        headers={
            "Accept": "application/json",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urlopen(req, timeout=timeout) as response:
            raw = response.read().decode("utf-8")
    except HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="ignore")
        try:
            data = json.loads(raw) if raw else {}
        except json.JSONDecodeError:
            raise ZarinPalError(f"Gateway HTTP error ({exc.code}).") from exc
        errors = data.get("errors") or {}
        message = (
            errors.get("message")
            if isinstance(errors, dict)
            else "Gateway request failed."
        )
        code = errors.get("code") if isinstance(errors, dict) else exc.code
        raise ZarinPalError(message or "Gateway request failed.", code=code) from exc
    except (URLError, TimeoutError) as exc:
        raise ZarinPalError("Could not reach the payment gateway.") from exc

    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ZarinPalError("Invalid response from the payment gateway.") from exc


def request_payment(amount_toman, *, description, callback_url=None):
    """Creates a ZarinPal payment request and returns (authority, payment_url)."""
    payload = {
        "merchant_id": settings.ZARINPAL_MERCHANT_ID,
        "amount": amount_toman,
        "currency": "IRT",
        "description": description,
        "callback_url": callback_url or settings.ZARINPAL_CALLBACK_URL,
    }
    response = _post_json("/pg/v4/payment/request.json", payload)
    data = response.get("data")
    if isinstance(data, dict) and data.get("code") == 100 and data.get("authority"):
        authority = data["authority"]
        payment_url = f"{settings.ZARINPAL_BASE_URL}/pg/StartPay/{authority}"
        return authority, payment_url

    errors = response.get("errors") or {}
    message = (
        errors.get("message")
        if isinstance(errors, dict)
        else "Could not initialize payment."
    )
    code = errors.get("code") if isinstance(errors, dict) else None
    raise ZarinPalError(message or "Could not initialize payment.", code=code)


def verify_payment(authority, amount_toman):
    """Verifies a ZarinPal payment and returns (ref_id, code)."""
    payload = {
        "merchant_id": settings.ZARINPAL_MERCHANT_ID,
        "amount": amount_toman,
        "authority": authority,
    }
    response = _post_json("/pg/v4/payment/verify.json", payload)
    data = response.get("data")
    if isinstance(data, dict) and data.get("code") in (100, 101):
        return str(data.get("ref_id") or ""), data["code"]

    errors = response.get("errors") or {}
    message = (
        errors.get("message")
        if isinstance(errors, dict)
        else "Payment verification failed."
    )
    code = errors.get("code") if isinstance(errors, dict) else None
    raise ZarinPalError(message or "Payment verification failed.", code=code)
