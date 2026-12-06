import uuid
from datetime import timedelta

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

from contacts.models import TrustedContact
from core.models import OwnedModel, TimeStampedModel
from places.models import SafeLocation
from trips.exceptions import InvalidTripStateError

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

    @property
    def is_editable(self):
        return self.status == self.Status.PLANNED

    @property
    def can_check_in(self):
        return self.status in (self.Status.ACTIVE, self.Status.REMINDED, self.Status.ESCALATED)

    def _transition(self, new_status, allowed_from):
        if self.status not in allowed_from:
            raise InvalidTripStateError(
                f'A trip that is {self.get_status_display().lower()} '
                f'cannot become {self.Status(new_status).label.lower()}.'
            )
        self.status = new_status
        self.save(update_fields=['status', 'updated_at'])

    def start(self):
        if not self.contacts.exists():
            raise InvalidTripStateError('Add at least one contact before starting the trip.')
        self._transition(self.Status.ACTIVE, [self.Status.PLANNED])

    def mark_reminded(self):
        self._transition(self.Status.REMINDED, [self.Status.ACTIVE])

    def escalate(self):
        self._transition(self.Status.ESCALATED, [self.Status.REMINDED])

    def mark_arrived(self):
        self._transition(
            self.Status.ARRIVED,
            [self.Status.ACTIVE, self.Status.REMINDED, self.Status.ESCALATED],
        )

    def cancel(self):
        self._transition(
            self.Status.CANCELLED,
            [self.Status.PLANNED, self.Status.ACTIVE, self.Status.REMINDED],
        )

    def resolve(self):
        self._transition(self.Status.RESOLVED, [self.Status.ESCALATED])


class CheckIn(TimeStampedModel):
    trip = models.ForeignKey(Trip, on_delete=models.CASCADE, related_name='checkins')
    note = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Check-in for {self.trip} at {self.created_at:%Y-%m-%d %H:%M}'