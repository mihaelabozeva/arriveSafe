from django.db.models import Q
from django.utils import timezone
from rest_framework import serializers

from contacts.models import TrustedContact
from places.models import SafeLocation
from trips.models import Trip


class TripSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Trip
        fields = (
            'id', 'title', 'destination', 'expected_arrival', 'grace_minutes',
            'status', 'status_display', 'contacts', 'notes', 'share_token', 'created_at',
        )
        read_only_fields = ('status', 'share_token', 'created_at')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get('request')
        if request is not None and request.user.is_authenticated:
            # The same rule as in the HTML form: only my own contacts and places.
            self.fields['destination'].queryset = SafeLocation.objects.filter(
                Q(owner=request.user) | Q(is_public=True, is_verified=True)
            )
            self.fields['contacts'].child_relation.queryset = TrustedContact.objects.filter(owner=request.user)

    def validate_expected_arrival(self, value):
        if value <= timezone.now():
            raise serializers.ValidationError('The expected arrival must be in the future.')
        return value


class ShareSerializer(serializers.ModelSerializer):
    #minimal data for the public share link: no email, no contacts, no notes

    traveller = serializers.CharField(source='owner.profile.display_name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    destination = serializers.SerializerMethodField()
    last_checkin = serializers.SerializerMethodField()

    class Meta:
        model = Trip
        fields = ('traveller', 'title', 'destination', 'status', 'status_display',
                  'expected_arrival', 'last_checkin')

    def get_destination(self, trip):
        return trip.destination.name if trip.destination else None

    def get_last_checkin(self, trip):
        checkin = trip.checkins.first()
        return checkin.created_at if checkin else None


class LocationSerializer(serializers.ModelSerializer):
    category_display = serializers.CharField(source='get_category_display', read_only=True)

    class Meta:
        model = SafeLocation
        fields = ('id', 'name', 'address', 'category', 'category_display', 'latitude', 'longitude')