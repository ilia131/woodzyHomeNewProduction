from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.commerce.models import Order, Reservation
from apps.commerce.services import transition_order

from .models import Payment, PaymentEvent, PaymentProvider
from .providers.base import GatewayRejected, GatewayUnavailable
from .providers.registry import ADAPTERS


OPEN_STATES = {Payment.Status.CREATED, Payment.Status.INITIATED, Payment.Status.PENDING, Payment.Status.REQUIRES_ACTION}


def available_providers():
    codes = [code for code, adapter in ADAPTERS.items() if adapter.configured()]
    return PaymentProvider.objects.filter(active=True, code__in=codes).order_by("code")


def has_payable_snapshot(order):
    items = list(order.lines.values_list("unit_price", "quantity", "reservation__state"))
    return (
        bool(items)
        and all(state == Reservation.State.HELD and quantity > 0 for _, quantity, state in items)
        and sum(price * quantity for price, quantity, _ in items) == order.subtotal
        and 0 <= order.discount <= order.subtotal
        and order.total == order.subtotal - order.discount + order.shipping_cost
    )


@transaction.atomic
def start_payment(customer, number, code, key):
    order = Order.objects.select_for_update().filter(number=number, customer=customer).first()
    if not order:
        raise ValidationError("سفارش پیدا نشد.")
    previous = order.payments.filter(idempotency_key=key).first()
    if previous:
        if previous.provider.code != code:
            raise ValidationError("شناسهٔ درخواست برای روش پرداخت دیگری استفاده شده است.")
        return previous
    if (order.status != Order.Status.AWAITING_PAYMENT or order.expires_at <= timezone.now()
            or order.total <= 0 or not has_payable_snapshot(order)):
        raise ValidationError("این سفارش قابل پرداخت نیست.")
    provider = available_providers().filter(code=code).first()
    if not provider:
        raise ValidationError("روش پرداخت در دسترس نیست.")
    existing = order.payments.filter(status__in=OPEN_STATES).first()
    if existing:
        if existing.provider_id != provider.pk:
            raise ValidationError("پرداخت فعال دیگری برای این سفارش وجود دارد.")
        return existing
    payment = Payment.objects.create(order=order, customer=customer, provider=provider,
                                     amount=order.total, idempotency_key=key)
    try:
        redirect = ADAPTERS[code].create_payment(payment)
    except GatewayRejected as error:
        payment.status = Payment.Status.FAILED
        payment.error_code = str(error.code)
    except GatewayUnavailable:
        # No checkout URL was given to the customer.
        payment.status = Payment.Status.FAILED
        payment.error_code = "unavailable"
    else:
        payment.provider_reference = redirect.reference
        payment.checkout_url = redirect.url
        payment.status = Payment.Status.REQUIRES_ACTION
    payment.save()
    PaymentEvent.objects.create(payment=payment, event_type="start", metadata={"code": payment.error_code}, processed=True)
    return payment


@transaction.atomic
def verify_payment(code, track_id):
    payment = Payment.objects.filter(provider__code=code, provider_reference=track_id).first()
    if payment is None:
        return None
    order = Order.objects.select_for_update().get(pk=payment.order_id)
    payment = Payment.objects.select_for_update().get(pk=payment.pk)
    if payment.status == Payment.Status.SUCCEEDED:
        return payment
    adapter = ADAPTERS[code]
    if not adapter.configured():
        return payment
    try:
        outcome = adapter.verify_payment(payment)
    except GatewayUnavailable:
        payment.status = Payment.Status.PENDING
        payment.error_code = "unavailable"
        payment.save(update_fields=["status", "error_code", "updated_at"])
        PaymentEvent.objects.create(payment=payment, event_type="verification_unavailable")
        return payment
    verified = (outcome.paid and outcome.amount == payment.amount * 10 and payment.amount == order.total
                and order.status == Order.Status.AWAITING_PAYMENT and has_payable_snapshot(order))
    if verified:
        transition_order(order.pk, Order.Status.PAID, payment_verified=True)
        payment.status = Payment.Status.SUCCEEDED
        payment.transaction_id = outcome.transaction
        payment.verified_at = timezone.now()
        payment.error_code = ""
    else:
        payment.status = Payment.Status.PENDING
        payment.error_code = str(outcome.code)
    payment.save()
    PaymentEvent.objects.create(payment=payment, event_type="verify", processed=verified,
                                metadata={"result": outcome.code, "amount": outcome.amount})
    return payment
