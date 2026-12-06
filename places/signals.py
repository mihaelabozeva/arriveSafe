from django.contrib.auth.models import Group, Permission


def assign_moderator_permissions(sender, **kwargs):
    try:
        group = Group.objects.get(name='Moderators')
        permission = Permission.objects.get(
            content_type__app_label='places',
            codename='can_verify_location',
        )
    except (Group.DoesNotExist, Permission.DoesNotExist):
        return
    group.permissions.add(permission)
