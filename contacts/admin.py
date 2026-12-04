from django.contrib import admin

from contacts.models import TrustedContact, Circle


@admin.register(TrustedContact)
class TrustedContactAdmin(admin.ModelAdmin):
    ...

@admin.register(Circle)
class CircleAdmin(admin.ModelAdmin):
    ...