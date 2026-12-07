from functools import partial

from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from alerts.models import Alert
from alerts.tasks import send_alert
from trips.models import Trip


@shared_task
def send_reminder(trip_id):
    #tell the traveller that their trip is late and ask them to check in
    trip = Trip.objects.select_related('owner').get(pk=trip_id)
    if trip.status != Trip.Status.REMINDED:
        return 'not needed'  # they already arrived or cancelled

    url = settings.SITE_URL + reverse('trips:detail', kwargs={'pk': trip.pk})
    message = (
        f'Hello,\n\nYour trip "{trip.title}" was expected to arrive at '
        f'{trip.expected_arrival:%H:%M}. Please check in or mark it as arrived: {url}\n\n'
        f'If you do not, your contacts will be alerted at {trip.alert_deadline:%H:%M}.'
    )
    send_mail('ArriveSafe reminder: are you there yet?', message,
              settings.DEFAULT_FROM_EMAIL, [trip.owner.email])
    return 'reminded'


@shared_task
def scan_overdue_trips():
    #move late trips forward
    #safe to run any number of times (idempotent)

    now = timezone.now()
    summary = {'reminded': 0, 'escalated': 0}

    # 1st- active trips past their arrival time -reminded
    with transaction.atomic():
        late = Trip.objects.select_for_update(skip_locked=True).filter(
            status=Trip.Status.ACTIVE, expected_arrival__lt=now,
        )
        for trip in late:
            trip.mark_reminded()
            transaction.on_commit(partial(send_reminder.delay, trip.pk))
            summary['reminded'] += 1

    # 2nd- reminded trips past the grace period - escalated, alerts created
    with transaction.atomic():
        reminded = Trip.objects.select_for_update(skip_locked=True).filter(
            status=Trip.Status.REMINDED, expected_arrival__lt=now,
        )
        for trip in reminded:
            if trip.alert_deadline > now:
                continue
            trip.escalate()
            for contact in trip.contacts.all():
                alert, created = Alert.objects.get_or_create(
                    trip=trip, contact=contact, level=Alert.Level.ESCALATION,
                )
                if created:
                    transaction.on_commit(partial(send_alert.delay, alert.pk))
            summary['escalated'] += 1

    return summary