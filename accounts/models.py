from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

# Create your models here.
class User(AbstractUser):
    email = models.EmailField(unique=True)

    def __str__(self):
        return self.username

class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='profile')
    display_name = models.CharField(max_length=150)
    avatar=models.ImageField(upload_to='profile_pics', blank=True)
    phone_number = models.CharField(max_length=15, blank=True)
    home_city = models.CharField(max_length=50, blank=True)
    default_grace_minutes = models.PositiveSmallIntegerField(validators=[MinValueValidator(5), MaxValueValidator(30)], default=15)

    def __str__(self):
        return self.display_name