from unittest import mock

from django.conf import settings
from django.core import mail
from django.db import IntegrityError, transaction
from django.test import TestCase

from alerts.models import Alert
from alerts.tasks import send_alert
from core.factories import make_contact, make_trip, make_user


class AlertTests(TestCase):
    def setUp(self):
        owner = make_user('maria')
        self.trip = make_trip(owner)
        self.contact = make_contact(owner)
        self.alert = Alert.objects.create(trip=self.trip, contact=self.contact)

    def test_same_alert_cannot_be_created_twice(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Alert.objects.create(trip=self.trip, contact=self.contact)

    def test_send_alert_emails_the_contact_only_once(self):
        self.assertEqual(send_alert(self.alert.pk), 'sent')
        self.alert.refresh_from_db()
        self.assertEqual(self.alert.status, Alert.Status.SENT)
        self.assertIsNotNone(self.alert.sent_at)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(settings.SITE_URL, mail.outbox[0].body)
        self.assertEqual(send_alert(self.alert.pk), 'already sent')
        self.assertEqual(len(mail.outbox), 1)

    def test_alert_is_marked_failed_when_every_retry_fails(self):
        with mock.patch('alerts.tasks.send_mail', side_effect=OSError('smtp down')):
            send_alert.apply(args=(self.alert.pk,), retries=5, throw=False)
        self.alert.refresh_from_db()
        self.assertEqual(self.alert.status, Alert.Status.FAILED)