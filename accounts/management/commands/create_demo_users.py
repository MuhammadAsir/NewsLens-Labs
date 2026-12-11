import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from accounts.models import UserProfile

# username -> (role, is_superuser)
DEMO_USERS = {
    "demo_user": (UserProfile.Role.USER, False),
    "demo_analyst": (UserProfile.Role.ANALYST, False),
    "demo_admin": (UserProfile.Role.USER, True),
}


class Command(BaseCommand):
    help = "Create (or update) demo_user, demo_analyst and demo_admin. Safe to run again."

    def add_arguments(self, parser):
        parser.add_argument("--password", help="Password for all demo users (or set DEMO_PASSWORD).")

    def handle(self, *args, **options):
        password = options["password"] or os.environ.get("DEMO_PASSWORD")
        if not password:
            raise CommandError("Give --password or set the DEMO_PASSWORD environment variable.")

        User = get_user_model()
        for username, (role, is_admin) in DEMO_USERS.items():
            user, created = User.objects.get_or_create(username=username)
            user.set_password(password)
            user.is_staff = is_admin
            user.is_superuser = is_admin
            user.save()
            UserProfile.objects.update_or_create(user=user, defaults={"role": role})
            self.stdout.write(f"{'created' if created else 'updated'}: {username} ({role})")
