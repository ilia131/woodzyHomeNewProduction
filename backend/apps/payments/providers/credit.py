from .base import PaymentAdapter


class TorobPay(PaymentAdapter):
    """Merchant checkout adapter boundary for Torob Pay."""


class Digipay(PaymentAdapter):
    """Merchant checkout adapter boundary for Digipay credit."""


class Tara(PaymentAdapter):
    """Merchant checkout adapter boundary for Tara credit."""


class SnappPay(PaymentAdapter):
    """Merchant checkout adapter boundary for SnappPay installments."""
