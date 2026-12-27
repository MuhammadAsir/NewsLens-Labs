from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase

from .models import UserProfile


class UserProfileTests(TestCase):
    def setUp(self):
        # the post_save signal (accounts/signals.py) creates the profile automatically
        self.user = get_user_model().objects.create_user("rahim", password="pw-12345-xyz")

    def test_default_role_is_user_and_str(self):
        profile = self.user.profile
        self.assertEqual(profile.role, "user")
        self.assertEqual(str(profile), "rahim (user)")

    def test_one_profile_per_user(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            UserProfile.objects.create(user=self.user)

    def test_deleting_user_deletes_profile(self):
        self.user.delete()
        self.assertEqual(UserProfile.objects.count(), 0)
