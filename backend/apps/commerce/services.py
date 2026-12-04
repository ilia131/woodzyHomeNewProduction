from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.catalog.selectors import public_category_ids
from apps.inventory.services import change_stock
from apps.shipping.models import Shipment, ShipmentEvent
from apps.shipping.services import shipping_quotes

from .models import Address, Cart, CartLine, Order, OrderEvent, OrderLine, Reservation


def cart_lines(cart):
    return cart.lines.select_related("variant__product__category", "variant__stock").order_by("variant_id")


def coupon_discount(coupon, subtotal):
    now = timezone.now()
    if (not coupon or not coupon.active or subtotal < coupon.minimum_subtotal
            or (coupon.starts_at and coupon.starts_at > now)
            or (coupon.expires_at and coupon.expires_at <= now)):
        return 0
    return min(coupon.amount, subtotal)


def validate_sale(variant, quantity, categories=None):
    allowed = public_category_ids() if categories is None else categories
    if not variant.active or not variant.product.active or variant.product.category_id not in allowed:
        raise ValidationError("این محصول قابل سفارش نیست.")
    stock = getattr(variant, "stock", None)
    if stock is None or stock.available < quantity:
        raise ValidationError("موجودی این محصول کافی نیست.")


@transaction.atomic
def set_quantity(cart, variant, quantity):
    Cart.objects.select_for_update().get(pk=cart.pk)
    if quantity:
        validate_sale(variant, quantity)
        CartLine.objects.update_or_create(cart=cart, variant=variant, defaults={"quantity": quantity})
    else:
        CartLine.objects.filter(cart=cart, variant=variant).delete()


@transaction.atomic
def add_quantity(cart, variant, quantity):
    Cart.objects.select_for_update().get(pk=cart.pk)
    if quantity < 1:
        raise ValidationError("تعداد محصول باید حداقل یک عدد باشد.")
    line = CartLine.objects.filter(cart=cart, variant=variant).first()
    quantity += line.quantity if line else 0
    if not 1 <= quantity <= 99:
        raise ValidationError("تعداد محصول در سبد بیش از حد مجاز است.")
    set_quantity(cart, variant, quantity)


@transaction.atomic
def customer_cart(customer, guest_token=None):
    cart, _ = Cart.objects.select_for_update().get_or_create(customer=customer)
    if guest_token:
        guest = Cart.objects.select_for_update().filter(customer__isnull=True, token=guest_token).first()
        if guest:
            for line in cart_lines(guest):
                existing = CartLine.objects.filter(cart=cart, variant=line.variant).first()
                quantity = min(99, line.quantity + (existing.quantity if existing else 0))
                CartLine.objects.update_or_create(cart=cart, variant=line.variant, defaults={"quantity": quantity})
            guest.delete()
    return cart


@transaction.atomic
def checkout(*, customer, address_id, key, shipping_method):
    cart, _ = Cart.objects.select_for_update().get_or_create(customer=customer)
    prior = Order.objects.filter(customer=customer, checkout_key=key).first()
    if prior:
        return prior, False
    address = Address.objects.filter(customer=customer, pk=address_id).first()
    if address is None:
        raise ValidationError("نشانی ارسال معتبر نیست.")
    lines = list(cart_lines(cart))
    if not lines:
        raise ValidationError("سبد خرید خالی است.")
    quote = next((quote for quote in shipping_quotes(address, lines) if quote.method.code == shipping_method), None)
    if quote is None:
        raise ValidationError("روش ارسال برای این سبد و نشانی در دسترس نیست.")
    cost = quote.amount or 0
    status = Order.Status.PENDING if quote.amount is None else Order.Status.AWAITING_PAYMENT
    subtotal = sum(line.quantity * line.variant.unit_price for line in lines)
    discount = coupon_discount(cart.coupon, subtotal)
    if cart.coupon_id and not discount:
        raise ValidationError("کد تخفیف دیگر قابل استفاده نیست.")
    order = Order.objects.create(
        customer=customer, customer_contact={"name": customer.name, "phone": customer.phone},
        shipping_address={field: getattr(address, field) for field in
                          ("recipient", "phone", "province", "city", "postal_code", "line")},
        checkout_key=key, coupon_code=cart.coupon.code if cart.coupon_id else "", subtotal=subtotal,
        discount=discount, shipping_cost=cost, total=subtotal - discount + cost, status=status,
        expires_at=timezone.now() + (timedelta(days=2) if quote.amount is None else timedelta(minutes=30)),
    )
    categories = public_category_ids()
    for line in lines:
        variant = line.variant
        validate_sale(variant, line.quantity, categories)
        change_stock(variant.pk, reserved_delta=line.quantity, reason=f"رزرو سفارش {order.number}")
        item = OrderLine.objects.create(
            order=order, variant=variant, quantity=line.quantity, unit_price=variant.unit_price,
            product_snapshot={"name": variant.product.name, "slug": variant.product.slug},
            variant_snapshot={field: getattr(variant, field) for field in
                              ("sku", "color", "material", "size", "weight_grams", "length_cm", "width_cm", "height_cm")},
        )
        Reservation.objects.create(line=item)
    shipment = Shipment.objects.create(
        order=order, method=quote.method, method_name=quote.method.name, estimated_days=quote.method.delivery_days,
        status=Shipment.Status.QUOTE_REQUIRED if quote.amount is None else Shipment.Status.READY,
    )
    ShipmentEvent.objects.create(shipment=shipment, status=shipment.status, actor=customer)
    OrderEvent.objects.create(order=order, status=order.status, actor=customer)
    cart.lines.all().delete()
    cart.coupon = None
    cart.save(update_fields=["coupon"])
    if order.status == Order.Status.AWAITING_PAYMENT and order.total == 0:
        order = transition_order(order.pk, Order.Status.PROCESSING, actor=customer)
    return order, True


STATUS = Order.Status
TRANSITIONS = {
    STATUS.PENDING: {STATUS.AWAITING_PAYMENT, STATUS.CANCELLED},
    STATUS.AWAITING_PAYMENT: {STATUS.PAID, STATUS.CANCELLED},
    STATUS.PAID: {STATUS.PROCESSING, STATUS.REFUND_REQUESTED},
    STATUS.PROCESSING: {STATUS.PACKAGING, STATUS.REFUND_REQUESTED},
    STATUS.PACKAGING: {STATUS.READY_TO_SHIP},
    STATUS.READY_TO_SHIP: {STATUS.SHIPPED},
    STATUS.SHIPPED: {STATUS.DELIVERED},
    STATUS.DELIVERED: {STATUS.REFUND_REQUESTED},
    STATUS.REFUND_REQUESTED: {STATUS.PARTIALLY_REFUNDED, STATUS.REFUNDED},
    STATUS.PARTIALLY_REFUNDED: {STATUS.REFUNDED},
}


@transaction.atomic
def transition_order(order_id, target, *, actor=None, payment_verified=False):
    order = Order.objects.select_for_update().get(pk=order_id)
    if order.status == target:
        return order
    no_payment_due = (order.status == STATUS.AWAITING_PAYMENT and target == STATUS.PROCESSING and order.total == 0)
    if target not in TRANSITIONS.get(order.status, set()) and not no_payment_due:
        raise ValidationError("تغییر وضعیت سفارش مجاز نیست.")
    if target in {STATUS.PAID, STATUS.PARTIALLY_REFUNDED, STATUS.REFUNDED} and not payment_verified:
        raise ValidationError("تأیید پرداخت یا بازپرداخت الزامی است.")
    if target == STATUS.CANCELLED and order.payments.filter(
        status__in=("CREATED", "INITIATED", "PENDING", "REQUIRES_ACTION"),
    ).exists():
        raise ValidationError("ابتدا باید وضعیت پرداخت سفارش مشخص شود.")
    if target in {STATUS.CANCELLED, STATUS.PAID} or no_payment_due:
        reservations = Reservation.objects.filter(line__order=order, state=Reservation.State.HELD)
        for reservation in reservations.select_related("line").order_by("line__variant_id"):
            quantity = reservation.line.quantity
            deduct = target == STATUS.PAID or no_payment_due
            change_stock(reservation.line.variant_id, reserved_delta=-quantity,
                         on_hand_delta=-quantity if deduct else 0, reason=f"سفارش {order.number}", actor=actor)
            reservation.state = Reservation.State.DEDUCTED if deduct else Reservation.State.RELEASED
            reservation.save(update_fields=["state"])
    order.status = target
    order.save(update_fields=["status"])
    OrderEvent.objects.create(order=order, status=target, actor=actor)
    return order
