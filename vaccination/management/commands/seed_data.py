import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from vaccination.models import Slot


SLOTS = (
    (1, "Flu Morning", 1, "2027-01-11", 6),
    (2, "Child Vaccines AM", 2, "2027-01-11", 5),
    (3, "Travel Clinic", 3, "2027-01-12", 8),
    (4, "Flu Evening", 1, "2027-01-10", 10),
    (5, "Child Vaccines PM", 2, "2027-01-13", 4),
    (6, "Travel Clinic Plus", 3, "2027-01-14", 6),
)


class Command(BaseCommand):
    help = "Create or update the six assessment slots and the staff_demo account."

    @transaction.atomic
    def handle(self, *args, **options):
        for pk, title, vaccine_type, date, seats in SLOTS:
            Slot.objects.update_or_create(
                pk=pk,
                defaults={"title": title, "type": vaccine_type, "date": date, "seats": seats},
            )
        user_model = get_user_model()
        staff, created = user_model.objects.get_or_create(
            username="staff_demo", defaults={"is_staff": True, "is_active": True}
        )
        changed = False
        if not staff.is_staff:
            staff.is_staff = True
            changed = True
        if not staff.is_active:
            staff.is_active = True
            changed = True
        password = os.environ.get("STAFF_DEMO_PASSWORD")
        if password:
            staff.set_password(password)
            changed = True
        elif created:
            staff.set_unusable_password()
            changed = True
        if changed:
            staff.save()
        self.stdout.write(self.style.SUCCESS("Six slots are ready; no bookings were created."))
        if password:
            self.stdout.write("staff_demo password was set from STAFF_DEMO_PASSWORD.")
        else:
            self.stdout.write("Set a password with: python manage.py set_staff_password")
