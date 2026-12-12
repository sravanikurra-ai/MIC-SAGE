import os

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Create the configured staff superuser if it does not already exist."

    def handle(self, *args, **options):
        username = os.environ.get("MIC_ADMIN_USERNAME", "").strip()
        email = os.environ.get("MIC_ADMIN_EMAIL", "").strip()
        password = os.environ.get("MIC_ADMIN_PASSWORD", "")

        if not any((username, email, password)):
            self.stdout.write("Admin bootstrap is not configured; skipping.")
            return
        if not username or not password:
            raise CommandError(
                "Set both MIC_ADMIN_USERNAME and MIC_ADMIN_PASSWORD to bootstrap an administrator."
            )

        user_model = get_user_model()
        existing_user = user_model.objects.filter(username=username).first()
        if existing_user:
            if existing_user.is_staff:
                self.stdout.write("Administrator account already exists; no changes made.")
                return
            raise CommandError(
                "MIC_ADMIN_USERNAME belongs to a non-staff account. Choose a different username."
            )

        user = user_model(username=username, email=email)
        try:
            validate_password(password, user=user)
        except ValidationError as error:
            raise CommandError(
                "MIC_ADMIN_PASSWORD does not meet the configured password requirements."
            ) from error

        user_model.objects.create_superuser(
            username=username,
            email=email,
            password=password,
        )
        self.stdout.write(self.style.SUCCESS("Administrator account created."))
