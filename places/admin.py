from django.contrib import admin

from places.models import SafeLocation


@admin.register(SafeLocation)
class SafeLocationAdmin(admin.ModelAdmin):
    ...
