from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail
from django.urls import reverse
from django.utils import timezone

from alerts.models import Alert


@shared_task(bind=True, max_retries=5)
def send_alert(self, alert_id):
    #mail one contact about one overdue trip
    #retries with growing delays if sending fails
    alert = Alert.objects.select_related('trip__owner__profile', 'contact').get(pk=alert_id)

    if alert.status == Alert.Status.SENT:
        return 'already sent'  # idempotent - never email twice

    trip = alert.trip
    traveller = trip.owner.profile.display_name
    share_url = settings.SITE_URL + reverse('trips:share', kwargs={'token': trip.share_token})

    subject = f'ArriveSafe alert: {traveller} has not checked in'
    message = (
        f'Hello {alert.contact.name},\n\n'
        f'{traveller} was expected to arrive at {trip.expected_arrival:%d %b %Y, %H:%M} '
        f'("{trip.title}") but has not checked in.\n\n'
        f'Please try to contact {traveller}. You can see the latest status here:\n{share_url}\n\n'
        f'ArriveSafe is not a replacement for emergency services. '
        f'If you believe someone is in danger, call your local emergency number (112 in the EU).'
    )

    try:
        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [alert.contact.email], fail_silently=False)
    except Exception as exc:
        if self.request.retries >= self.max_retries:
            Alert.objects.filter(pk=alert.pk).update(status=Alert.Status.FAILED)
            raise
        raise self.retry(exc=exc, countdown=30 * 2 ** self.request.retries)

    alert.status = Alert.Status.SENT
    alert.sent_at = timezone.now()
    alert.save(update_fields=['status', 'sent_at', 'updated_at'])
    return 'sent'