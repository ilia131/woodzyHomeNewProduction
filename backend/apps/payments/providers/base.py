from dataclasses import dataclass


class GatewayUnavailable(Exception):
    pass


class GatewayRejected(Exception):
    def __init__(self, code):
        self.code = code


class UnsupportedOperation(Exception):
    pass


@dataclass(frozen=True)
class PaymentRedirect:
    reference: str
    url: str


@dataclass(frozen=True)
class Verification:
    code: int
    amount: int | None
    transaction: str
    paid: bool


class PaymentAdapter:
    def configured(self):
        return False

    def create_payment(self, payment):
        raise UnsupportedOperation

    def verify_payment(self, payment):
        raise UnsupportedOperation

    def get_payment_status(self, payment):
        raise UnsupportedOperation

    def cancel_payment(self, payment):
        raise UnsupportedOperation

    def refund_payment(self, payment, amount=None):
        raise UnsupportedOperation

    def eligibility(self, customer, amount):
        raise UnsupportedOperation
