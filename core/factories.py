from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone

from config.celery import app as celery_app
from contacts.models import TrustedContact
from trips.models import Trip

PASSWORD = 'Str0ng-Pass-9271'


def make_user(username='maria'):
    return get_user_model().objects.create_user(
        username=username, email=f'{username}@example.com', password=PASSWORD,
    )


def make_contact(owner, name='Ivan', email='ivan@example.com'):
    return TrustedContact.objects.create(owner=owner, name=name, email=email)


def make_trip(owner, **kwargs):
    defaults = {'title': 'Night bus', 'expected_arrival': timezone.now() + timedelta(hours=1)}
    defaults.update(kwargs)
    return Trip.objects.create(owner=owner, **defaults)


class EagerCeleryMixin:
    """Run Celery tasks immediately during a test, even when REDIS_URL is set."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._old_eager = celery_app.conf.task_always_eager
        cls._old_propagates = celery_app.conf.task_eager_propagates
        celery_app.conf.task_always_eager = True
        celery_app.conf.task_eager_propagates = True

    @classmethod
    def tearDownClass(cls):
        celery_app.conf.task_always_eager = cls._old_eager
        celery_app.conf.task_eager_propagates = cls._old_propagates
        super().tearDownClass()