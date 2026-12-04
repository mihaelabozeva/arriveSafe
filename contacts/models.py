import uuid

from django.db import models

from core.models import OwnedModel


class TrustedContact(OwnedModel):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    phone_number = models.CharField(max_length=20, blank=True)
    is_confirmed = models.BooleanField(default=False)
    confirmation_token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)

    class Meta:
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(fields=['owner', 'email'], name='unique_contact_email_per_owner'),
        ]

    def __str__(self):
        return f'{self.name} <{self.email}>'


class Circle(OwnedModel):
    name = models.CharField(max_length=80)
    contacts = models.ManyToManyField(TrustedContact, related_name='circles', blank=True)

    class Meta:
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(fields=['owner', 'name'], name='unique_circle_name_per_owner'),
        ]

    def __str__(self):
        return self.name