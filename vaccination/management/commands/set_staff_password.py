import getpass
import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Set the password for the staff_demo account without storing it in source code."

    def handle(self, *args, **options):
        password = os.environ.get("STAFF_DEMO_PASSWORD")
        if not password:
            password = getpass.getpass("New staff_demo password: ")
            confirm = getpass.getpass("Confirm password: ")
            if password != confirm:
                raise CommandError("Passwords did not match.")
        if len(password) < 8:
            raise CommandError("Use a password with at least 8 characters.")
        user, _ = get_user_model().objects.get_or_create(
            username="staff_demo", defaults={"is_staff": True, "is_active": True}
        )
        user.is_staff = True
        user.is_active = True
        user.set_password(password)
        user.save()
        self.stdout.write(self.style.SUCCESS("Password set for staff_demo."))
