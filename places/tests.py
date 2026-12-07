from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from core.factories import PASSWORD, make_user
from places.forms import LocationForm
from places.models import SafeLocation


class LocationFormTests(TestCase):
    def data(self, **extra):
        data = {'name': 'Home', 'address': '1 Main St', 'category': 'home', 'latitude': '', 'longitude': ''}
        data.update(extra)
        return data

    def test_latitude_out_of_range_is_rejected(self):
        form = LocationForm(data=self.data(latitude='200', longitude='24'))
        self.assertFalse(form.is_valid())
        self.assertIn('latitude', form.errors)

    def test_latitude_without_longitude_is_rejected(self):
        form = LocationForm(data=self.data(latitude='42.1'))
        self.assertFalse(form.is_valid())
        self.assertIn('longitude', form.errors)


class LocationViewTests(TestCase):
    def setUp(self):
        self.owner = make_user('maria')
        self.other = make_user('petar')
        self.client.login(username='maria', password=PASSWORD)

    def make_place(self, **kwargs):
        defaults = {'owner': self.owner, 'name': 'Cafe', 'address': '1 Main St', 'category': 'public'}
        defaults.update(kwargs)
        return SafeLocation.objects.create(**defaults)

    def test_other_users_place_gives_404(self):
        place = self.make_place(owner=self.other)
        response = self.client.get(reverse('places:detail', kwargs={'pk': place.pk}))
        self.assertEqual(response.status_code, 404)

    def test_public_list_shows_only_verified_public_places(self):
        self.make_place(name='Private spot')
        self.make_place(name='Waiting spot', is_public=True)
        self.make_place(name='Open spot', is_public=True, is_verified=True)
        response = self.client.get(reverse('places:public'))
        self.assertContains(response, 'Open spot')
        self.assertNotContains(response, 'Private spot')
        self.assertNotContains(response, 'Waiting spot')

    def test_regular_user_gets_403_on_moderation_pages(self):
        place = self.make_place(is_public=True)
        self.assertEqual(self.client.get(reverse('places:moderation')).status_code, 403)
        response = self.client.post(reverse('places:verify', kwargs={'pk': place.pk}))
        self.assertEqual(response.status_code, 403)

    def test_moderator_can_verify_a_public_place(self):
        moderator = make_user('mod')
        moderator.groups.add(Group.objects.get(name='Moderators'))
        place = self.make_place(is_public=True)
        self.client.logout()
        self.client.login(username='mod', password=PASSWORD)
        response = self.client.post(reverse('places:verify', kwargs={'pk': place.pk}))
        self.assertRedirects(response, reverse('places:moderation'))
        place.refresh_from_db()
        self.assertTrue(place.is_verified)
        self.assertEqual(place.verified_by, moderator)

    def test_editing_a_verified_place_sends_it_back_to_review(self):
        place = self.make_place(is_public=True, is_verified=True)
        response = self.client.post(reverse('places:update', kwargs={'pk': place.pk}), {
            'name': 'Cafe renamed', 'address': '1 Main St', 'category': 'public',
            'is_public': 'on', 'latitude': '', 'longitude': '',
        })
        self.assertRedirects(response, reverse('places:detail', kwargs={'pk': place.pk}))
        place.refresh_from_db()
        self.assertFalse(place.is_verified)