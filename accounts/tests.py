from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from accounts.forms import ProfileForm
from accounts.models import Profile
from core.factories import PASSWORD, make_user


class ProfileSignalTests(TestCase):
    def test_profile_is_created_with_username_as_display_name(self):
        user = make_user('maria')
        self.assertEqual(user.profile.display_name, 'maria')

    def test_saving_user_again_does_not_create_a_second_profile(self):
        user = make_user()
        user.first_name = 'Maria'
        user.save()
        self.assertEqual(Profile.objects.filter(user=user).count(), 1)

    def test_email_must_be_unique(self):
        make_user('maria')
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                get_user_model().objects.create_user(
                    username='other', email='maria@example.com', password=PASSWORD,
                )


class RegisterTests(TestCase):
    def setUp(self):
        self.url = reverse('accounts:register')
        self.data = {
            'username': 'newuser',
            'email': 'new@example.com',
            'display_name': 'New Person',
            'password1': PASSWORD,
            'password2': PASSWORD,
        }

    def test_register_creates_user_profile_and_group(self):
        response = self.client.post(self.url, self.data)
        self.assertRedirects(response, reverse('accounts:login'))
        user = get_user_model().objects.get(username='newuser')
        self.assertEqual(user.profile.display_name, 'New Person')
        self.assertTrue(user.groups.filter(name='Users').exists())

    def test_register_rejects_duplicate_email(self):
        make_user('maria')
        self.data['email'] = 'maria@example.com'
        response = self.client.post(self.url, self.data)
        self.assertEqual(response.status_code, 200)
        self.assertIn('email', response.context['form'].errors)
        self.assertFalse(get_user_model().objects.filter(username='newuser').exists())


class ProfileViewTests(TestCase):
    def test_profile_requires_login(self):
        url = reverse('accounts:profile')
        response = self.client.get(url)
        self.assertRedirects(response, f"{reverse('accounts:login')}?next={url}")

    def test_profile_can_be_updated(self):
        user = make_user()
        self.client.login(username='maria', password=PASSWORD)
        response = self.client.post(reverse('accounts:profile_edit'), {
            'display_name': 'Maria I.',
            'phone_number': '+359 88 123 4567',
            'home_city': 'Plovdiv',
            'default_grace_minutes': 20,
        })
        self.assertRedirects(response, reverse('accounts:profile'))
        profile = Profile.objects.get(user=user)
        self.assertEqual(profile.display_name, 'Maria I.')
        self.assertEqual(profile.default_grace_minutes, 20)

    def test_profile_form_rejects_bad_phone_number(self):
        form = ProfileForm(data={
            'display_name': 'Maria', 'phone_number': 'abc',
            'home_city': '', 'default_grace_minutes': 15,
        })
        self.assertFalse(form.is_valid())
        self.assertIn('phone_number', form.errors)


class GroupPermissionTests(TestCase):
    def test_users_group_manages_trips_but_cannot_verify_places(self):
        codenames = set(Group.objects.get(name='Users').permissions.values_list('codename', flat=True))
        self.assertIn('add_trip', codenames)
        self.assertNotIn('can_verify_location', codenames)