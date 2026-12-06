from django.contrib.auth import get_user_model
from django.db.models.signals import post_save
from django.dispatch.dispatcher import receiver

from accounts.models import Profile

from django.contrib.auth.models import Group, Permission
from django.db.models import Q

UserModel=get_user_model()

# signal receiver func to create a new profile when a new user is created
@receiver(post_save, sender=UserModel)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance, display_name=instance.username)

USER_PERMISSION_MODELS = {
    'contacts': ['trustedcontact', 'circle'],
    'places': ['safelocation'],
    'trips': ['trip', 'checkin'],
}


def assign_user_permissions(sender, **kwargs):
    try:
        group = Group.objects.get(name='Users')
    except Group.DoesNotExist:
        return

    query = Q(content_type__app_label='alerts', codename='view_alert')
    for app_label, model_names in USER_PERMISSION_MODELS.items():
        query |= Q(content_type__app_label=app_label, content_type__model__in=model_names)

    permissions = Permission.objects.filter(query).exclude(codename='can_verify_location')
    group.permissions.add(*permissions)