from django import forms
from django.core.files.uploadedfile import UploadedFile

from places.models import SafeLocation

MAX_PHOTO_SIZE = 2 * 1024 * 1024  # 2 mb

class LocationForm(forms.ModelForm):
    class Meta:
        model = SafeLocation
        exclude = ('owner', 'is_verified', 'verified_by')
        labels = {
            'name': 'Place name',
            'address': 'Address',
            'category': 'Type of place',
            'photo': 'Photo',
            'is_public': 'Share as a public place',
        }
        help_texts = {
            'address': 'Street and city, so your contacts can find it.',
            'latitude': 'Optional. Between -90 and 90.',
            'longitude': 'Optional. Between -180 and 180.',
            'photo': 'Optional. JPG or PNG, up to 2 MB.',
            'is_public': 'Public places are reviewed by a moderator before they appear on the public page.',
        }
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': "e.g. Mum's flat"}),
            'address': forms.TextInput(attrs={'placeholder': 'e.g. 12 Vasil Levski St, Plovdiv'}),
            'latitude': forms.NumberInput(attrs={'placeholder': 'e.g. 42.1354', 'step': 'any'}),
            'longitude': forms.NumberInput(attrs={'placeholder': 'e.g. 24.7453', 'step': 'any'}),
        }
        error_messages = {
            'name': {'required': 'Please give this place a name.'},
            'address': {'required': 'Please enter an address.'},
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean_latitude(self):
        latitude = self.cleaned_data.get('latitude')
        if latitude is not None and not -90 <= latitude <= 90:
            raise forms.ValidationError('Latitude must be between -90 and 90.')
        return latitude

    def clean_longitude(self):
        longitude = self.cleaned_data.get('longitude')
        if longitude is not None and not -180 <= longitude <= 180:
            raise forms.ValidationError('Longitude must be between -180 and 180.')
        return longitude

    def clean_photo(self):
        photo = self.cleaned_data.get('photo')
        # only newly uploaded file has a size to check
        # an unchanged photo is skipped.
        if isinstance(photo, UploadedFile) and photo.size > MAX_PHOTO_SIZE:
            raise forms.ValidationError('The photo is too large. Maximum size is 2 MB.')
        return photo

    def clean(self):
        cleaned_data = super().clean()
        latitude = cleaned_data.get('latitude')
        longitude = cleaned_data.get('longitude')
        if (latitude is None) != (longitude is None):
            missing = 'longitude' if longitude is None else 'latitude'
            self.add_error(missing, 'Enter both latitude and longitude, or leave both empty.')
        return cleaned_data