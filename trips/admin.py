from django.contrib import admin

from trips.models import Trip, CheckIn


@admin.register(Trip)
class TripAdmin(admin.ModelAdmin):
    ...

@admin.register(CheckIn)
class CheckInAdmin(admin.ModelAdmin):
    ...