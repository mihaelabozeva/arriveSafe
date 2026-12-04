from django.conf import settings
from django.db import models

from core.models import OwnedModel


class SafeLocation(OwnedModel):
    class Category(models.TextChoices):
        HOME = 'home', 'Home'
        WORK = 'work', 'Work'
        FRIEND = 'friend', 'Friend or family'
        PUBLIC = 'public', 'Public place'
        OTHER = 'other', 'Other'

    name = models.CharField(max_length=100)
    address = models.CharField(max_length=255)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    category = models.CharField(max_length=10, choices=Category.choices, default=Category.OTHER)
    photo = models.ImageField(upload_to='locations', blank=True)
    is_public = models.BooleanField(default=False)
    is_verified = models.BooleanField(default=False)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='verified_locations',
    )

    class Meta:
        ordering = ['name']
        permissions = [
            ('can_verify_location', 'Can verify public safe locations'),
        ]

    def __str__(self):
        return self.name