from django.db import models

from contacts.models import TrustedContact
from core.models import TimeStampedModel
from trips.models import Trip


class Alert(TimeStampedModel):
    class Level(models.TextChoices):
        ESCALATION = 'escalation', 'Escalation'
        ARRIVED = 'arrived', 'Arrival notice'

    class Channel(models.TextChoices):
        EMAIL = 'email', 'Email'

    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        SENT = 'sent', 'Sent'
        FAILED = 'failed', 'Failed'

    trip = models.ForeignKey(Trip, on_delete=models.CASCADE, related_name='alerts')
    contact = models.ForeignKey(TrustedContact, on_delete=models.CASCADE, related_name='alerts')
    level = models.CharField(max_length=12, choices=Level.choices, default=Level.ESCALATION)
    channel = models.CharField(max_length=10, choices=Channel.choices, default=Channel.EMAIL)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(fields=['trip', 'contact', 'level'], name='unique_alert_per_trip_contact_level'),
        ]

    def __str__(self):
        return f'{self.level} to {self.contact.name} for {self.trip}'