import uuid
from datetime import timedelta

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

from contacts.models import TrustedContact
from core.models import OwnedModel, TimeStampedModel
from places.models import SafeLocation


class Trip(OwnedModel):
    class Status(models.TextChoices):
        PLANNED = 'planned', 'Planned'
        ACTIVE = 'active', 'Active'
        REMINDED = 'reminded', 'Reminded'
        ESCALATED = 'escalated', 'Escalated'
        ARRIVED = 'arrived', 'Arrived'
        CANCELLED = 'cancelled', 'Cancelled'
        RESOLVED = 'resolved', 'Resolved'

    title = models.CharField(max_length=120)
    destination = models.ForeignKey(
        SafeLocation,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='trips',
    )
    expected_arrival = models.DateTimeField()
    grace_minutes = models.PositiveSmallIntegerField(
        default=15,
        validators=[MinValueValidator(5), MaxValueValidator(30)],
    )
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PLANNED)
    contacts = models.ManyToManyField(TrustedContact, related_name='trips', blank=True)
    share_token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-expected_arrival']

    def __str__(self):
        return self.title

    @property
    def alert_deadline(self):
        return self.expected_arrival + timedelta(minutes=self.grace_minutes)

    @property
    def is_overdue(self):
        return self.status in (self.Status.ACTIVE, self.Status.REMINDED) and timezone.now() > self.expected_arrival


class CheckIn(TimeStampedModel):
    trip = models.ForeignKey(Trip, on_delete=models.CASCADE, related_name='checkins')
    note = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Check-in for {self.trip} at {self.created_at:%Y-%m-%d %H:%M}'