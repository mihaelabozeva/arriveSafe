import uuid
from datetime import timedelta

from django.core.cache import cache
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase

from core.factories import make_contact, make_trip, make_user
from places.models import SafeLocation
from trips.models import Trip


class TripApiTests(APITestCase):
    def setUp(self):
        self.owner = make_user('maria')
        self.other = make_user('petar')
        self.trip = make_trip(self.owner)
        self.client.force_authenticate(self.owner)

    def payload(self, **extra):
        data = {
            'title': 'API trip',
            'expected_arrival': (timezone.now() + timedelta(days=1)).isoformat(),
            'grace_minutes': 15,
            'contacts': [],
        }
        data.update(extra)
        return data

    def test_anonymous_user_is_refused(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(reverse('api:trip-list')).status_code, 403)

    def test_list_returns_only_my_trips(self):
        make_trip(self.other, title='Not mine')
        response = self.client.get(reverse('api:trip-list'))
        titles = [trip['title'] for trip in response.json()['results']]
        self.assertEqual(titles, ['Night bus'])

    def test_create_sets_the_owner(self):
        response = self.client.post(reverse('api:trip-list'), self.payload(), format='json')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Trip.objects.get(title='API trip').owner, self.owner)

    def test_another_users_contact_is_rejected(self):
        stranger = make_contact(self.other, 'Spy', 'spy@example.com')
        response = self.client.post(
            reverse('api:trip-list'), self.payload(contacts=[stranger.pk]), format='json',
        )
        self.assertEqual(response.status_code, 400)

    def test_another_users_trip_gives_404(self):
        self.client.force_authenticate(self.other)
        response = self.client.get(reverse('api:trip-detail', kwargs={'pk': self.trip.pk}))
        self.assertEqual(response.status_code, 404)

    def test_start_without_contacts_gives_400(self):
        response = self.client.post(reverse('api:trip-start', kwargs={'pk': self.trip.pk}))
        self.assertEqual(response.status_code, 400)
        self.assertIn('contact', response.json()['detail'])

    def test_start_with_a_contact_activates_the_trip(self):
        self.trip.contacts.add(make_contact(self.owner))
        response = self.client.post(reverse('api:trip-start', kwargs={'pk': self.trip.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['status'], 'active')


class PublicApiTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.owner = make_user('maria')
        self.trip = make_trip(self.owner)
        self.trip.contacts.add(make_contact(self.owner, 'Ivan', 'ivan@example.com'))
        self.url = reverse('api:share', kwargs={'token': self.trip.share_token})

    def tearDown(self):
        cache.clear()

    def test_share_endpoint_is_public_and_minimal(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            set(response.json()),
            {'traveller', 'title', 'destination', 'status', 'status_display', 'expected_arrival', 'last_checkin'},
        )
        self.assertNotContains(response, 'ivan@example.com')

    def test_unknown_share_token_gives_404(self):
        response = self.client.get(reverse('api:share', kwargs={'token': uuid.uuid4()}))
        self.assertEqual(response.status_code, 404)

    def test_share_endpoint_is_throttled(self):
        statuses = [self.client.get(self.url).status_code for _ in range(31)]
        self.assertEqual(statuses[0], 200)
        self.assertEqual(statuses[-1], 429)

    def test_locations_endpoint_lists_only_verified_public_places(self):
        SafeLocation.objects.create(owner=self.owner, name='Private spot', address='1 St')
        SafeLocation.objects.create(owner=self.owner, name='Open spot', address='2 St',
                                    is_public=True, is_verified=True)
        response = self.client.get(reverse('api:locations'))
        names = [place['name'] for place in response.json()['results']]
        self.assertEqual(names, ['Open spot'])