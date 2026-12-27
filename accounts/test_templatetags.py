from django.contrib.auth import get_user_model
from django.test import TestCase

from accounts.templatetags.accounts_extras import email_name

User = get_user_model()


class EmailNameTests(TestCase):
    def test_part_before_the_at_sign(self):
        self.assertEqual(email_name(User(username="rahim", email="gaga@example.com")), "gaga")

    def test_username_when_there_is_no_email(self):
        self.assertEqual(email_name(User(username="rahim", email="")), "rahim")

    def test_username_when_the_part_before_the_at_sign_is_empty(self):
        self.assertEqual(email_name(User(username="rahim", email="@example.com")), "rahim")
