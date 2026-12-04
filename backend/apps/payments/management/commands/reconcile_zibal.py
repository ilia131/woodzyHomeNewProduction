from django.core.management.base import BaseCommand, CommandError

from apps.payments.services import verify_payment


class Command(BaseCommand):
    help = "بررسی دوبارهٔ پرداخت زیبال با شناسهٔ پیگیری"

    def add_arguments(self, parser):
        parser.add_argument("track_id")

    def handle(self, *args, **options):
        payment = verify_payment("zibal", options["track_id"])
        if payment is None:
            raise CommandError("پرداخت پیدا نشد.")
        self.stdout.write(payment.get_status_display())
