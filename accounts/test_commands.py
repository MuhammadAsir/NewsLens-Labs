import os
from io import StringIO
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from .models import UserProfile

User = get_user_model()
PASSWORD = "demo-pw-12345-xyz"


def run(**options):
    call_command("create_demo_users", stdout=StringIO(), **options)


class CreateDemoUsersTests(TestCase):
    def test_fails_without_a_password(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(CommandError):
                run()
        self.assertEqual(User.objects.count(), 0)

    def test_creates_three_users_with_the_right_roles(self):
        run(password=PASSWORD)
        user = User.objects.get(username="demo_user")
        analyst = User.objects.get(username="demo_analyst")
        admin = User.objects.get(username="demo_admin")
        self.assertEqual(user.profile.role, "user")
        self.assertEqual(analyst.profile.role, "analyst")
        self.assertTrue(admin.is_superuser and admin.is_staff)
        self.assertFalse(user.is_staff or user.is_superuser or analyst.is_staff or analyst.is_superuser)
        self.assertTrue(user.check_password(PASSWORD))

    def test_password_can_come_from_environment(self):
        with mock.patch.dict(os.environ, {"DEMO_PASSWORD": PASSWORD}):
            run()
        self.assertTrue(User.objects.get(username="demo_user").check_password(PASSWORD))

    def test_running_twice_gives_the_same_result(self):
        run(password=PASSWORD)
        run(password=PASSWORD)
        self.assertEqual(User.objects.count(), 3)
        self.assertEqual(UserProfile.objects.count(), 3)
        self.assertEqual(User.objects.get(username="demo_analyst").profile.role, "analyst")
