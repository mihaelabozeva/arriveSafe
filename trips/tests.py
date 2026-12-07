import uuid
from datetime import timedelta

from django.contrib.messages import get_messages
from django.core import mail
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from alerts.models import Alert
from core.factories import EagerCeleryMixin, PASSWORD, make_contact, make_trip, make_user
from trips.exceptions import InvalidTripStateError
from trips.forms import TripForm
from trips.models import CheckIn, Trip
from trips.tasks import scan_overdue_trips


class TripStateTests(TestCase):
    def setUp(self):
        self.owner = make_user()
        self.trip = make_trip(self.owner)

    def test_trip_cannot_start_without_a_contact(self):
        with self.assertRaises(InvalidTripStateError):
            self.trip.start()
        self.trip.refresh_from_db()
        self.assertEqual(self.trip.status, Trip.Status.PLANNED)

    def test_start_moves_planned_trip_to_active(self):
        self.trip.contacts.add(make_contact(self.owner))
        self.trip.start()
        self.assertEqual(self.trip.status, Trip.Status.ACTIVE)

    def test_planned_trip_cannot_be_escalated(self):
        with self.assertRaises(InvalidTripStateError):
            self.trip.escalate()

    def test_full_late_path_ends_resolved(self):
        self.trip.contacts.add(make_contact(self.owner))
        self.trip.start()
        self.trip.mark_reminded()
        self.trip.escalate()
        self.trip.resolve()
        self.assertEqual(self.trip.status, Trip.Status.RESOLVED)

    def test_arrived_trip_cannot_be_cancelled(self):
        self.trip.contacts.add(make_contact(self.owner))
        self.trip.start()
        self.trip.mark_arrived()
        with self.assertRaises(InvalidTripStateError):
            self.trip.cancel()


class TripFormTests(TestCase):
    def setUp(self):
        self.owner = make_user('maria')

    def data(self, arrival, **extra):
        data = {
            'title': 'Walk home',
            'destination': '',
            'expected_arrival': timezone.localtime(arrival).strftime('%Y-%m-%dT%H:%M'),
            'grace_minutes': 15,
            'notes': '',
        }
        data.update(extra)
        return data

    def test_arrival_in_the_past_is_rejected(self):
        form = TripForm(data=self.data(timezone.now() - timedelta(hours=1)), user=self.owner)
        self.assertFalse(form.is_valid())
        self.assertIn('expected_arrival', form.errors)

    def test_another_users_contact_is_rejected(self):
        stranger = make_contact(make_user('petar'), 'Spy', 'spy@example.com')
        form = TripForm(
            data=self.data(timezone.now() + timedelta(days=1), contacts=[stranger.pk]), user=self.owner,
        )
        self.assertFalse(form.is_valid())
        self.assertIn('contacts', form.errors)


class TripViewTests(TestCase):
    def setUp(self):
        self.owner = make_user('maria')
        self.other = make_user('petar')
        self.trip = make_trip(self.owner)
        self.client.login(username='maria', password=PASSWORD)

    def test_other_users_trip_gives_404(self):
        self.client.logout()
        self.client.login(username='petar', password=PASSWORD)
        response = self.client.get(reverse('trips:detail', kwargs={'pk': self.trip.pk}))
        self.assertEqual(response.status_code, 404)

    def test_starting_a_trip_without_contacts_shows_an_error(self):
        response = self.client.post(reverse('trips:action', kwargs={'pk': self.trip.pk, 'action': 'start'}))
        messages = [str(m) for m in get_messages(response.wsgi_request)]
        self.assertTrue(any('at least one contact' in m for m in messages))
        self.trip.refresh_from_db()
        self.assertEqual(self.trip.status, Trip.Status.PLANNED)

    def test_check_in_is_not_allowed_before_the_trip_starts(self):
        self.client.post(reverse('trips:checkin', kwargs={'pk': self.trip.pk}), {'note': 'Hi'})
        self.assertEqual(CheckIn.objects.count(), 0)

    def test_check_in_is_saved_on_an_active_trip(self):
        active = make_trip(self.owner, status=Trip.Status.ACTIVE)
        self.client.post(reverse('trips:checkin', kwargs={'pk': active.pk}), {'note': 'All fine'})
        self.assertEqual(CheckIn.objects.filter(trip=active).count(), 1)

    def test_active_trip_cannot_be_edited(self):
        active = make_trip(self.owner, status=Trip.Status.ACTIVE)
        response = self.client.get(reverse('trips:update', kwargs={'pk': active.pk}))
        self.assertEqual(response.status_code, 404)

    def test_share_page_is_public_and_hides_contacts(self):
        self.trip.contacts.add(make_contact(self.owner, 'Ivan', 'ivan@example.com'))
        self.client.logout()
        response = self.client.get(reverse('trips:share', kwargs={'token': self.trip.share_token}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'maria')
        self.assertNotContains(response, 'ivan@example.com')

    def test_unknown_share_token_gives_404(self):
        response = self.client.get(reverse('trips:share', kwargs={'token': uuid.uuid4()}))
        self.assertEqual(response.status_code, 404)


class OverdueScanTests(EagerCeleryMixin, TestCase):
    def setUp(self):
        self.owner = make_user('maria')
        self.contact = make_contact(self.owner, 'Ivan', 'ivan@example.com')

    def late_trip(self, status, minutes_late, grace=15):
        trip = make_trip(
            self.owner, status=status, grace_minutes=grace,
            expected_arrival=timezone.now() - timedelta(minutes=minutes_late),
        )
        trip.contacts.add(self.contact)
        return trip

    def scan(self):
        with self.captureOnCommitCallbacks(execute=True):
            return scan_overdue_trips()

    def test_late_active_trip_is_reminded(self):
        trip = self.late_trip(Trip.Status.ACTIVE, minutes_late=5)
        summary = self.scan()
        trip.refresh_from_db()
        self.assertEqual(trip.status, Trip.Status.REMINDED)
        self.assertEqual(summary['reminded'], 1)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['maria@example.com'])

    def test_reminded_trip_past_grace_is_escalated_and_contacts_are_emailed(self):
        trip = self.late_trip(Trip.Status.REMINDED, minutes_late=30)
        summary = self.scan()
        trip.refresh_from_db()
        self.assertEqual(trip.status, Trip.Status.ESCALATED)
        self.assertEqual(summary['escalated'], 1)
        self.assertEqual(Alert.objects.get().status, Alert.Status.SENT)
        self.assertEqual(mail.outbox[0].to, ['ivan@example.com'])

    def test_running_the_scan_twice_does_not_duplicate_anything(self):
        self.late_trip(Trip.Status.REMINDED, minutes_late=30)
        self.scan()
        self.scan()
        self.assertEqual(Alert.objects.count(), 1)
        self.assertEqual(len(mail.outbox), 1)

    def test_trip_still_inside_the_grace_period_is_not_escalated(self):
        trip = self.late_trip(Trip.Status.REMINDED, minutes_late=5)
        self.scan()
        trip.refresh_from_db()
        self.assertEqual(trip.status, Trip.Status.REMINDED)
        self.assertEqual(Alert.objects.count(), 0)