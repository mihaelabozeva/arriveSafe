from django.apps import AppConfig
from django.db.models.signals import post_migrate


class PlacesConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'places'

    def ready(self):
        from places.signals import assign_moderator_permissions
        post_migrate.connect(
            assign_moderator_permissions,
            sender=self,
            dispatch_uid='places_assign_moderator_permissions',
        )