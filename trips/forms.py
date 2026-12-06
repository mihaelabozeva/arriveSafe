from django import forms
from django.db.models import Q
from django.utils import timezone

from contacts.models import TrustedContact
from places.models import SafeLocation
from trips.models import CheckIn, Trip


class TripForm(forms.ModelForm):
    class Meta:
        model = Trip
        fields = ('title', 'destination', 'expected_arrival', 'grace_minutes', 'contacts', 'notes')
        labels = {
            'title': 'Trip name',
            'destination': 'Destination',
            'expected_arrival': 'Expected arrival',
            'grace_minutes': 'Grace period (minutes)',
            'contacts': 'Who should be alerted?',
            'notes': 'Notes',
        }
        help_texts = {
            'destination': 'Optional. Choose one of your places or a verified public place.',
            'expected_arrival': 'When you expect to arrive.',
            'grace_minutes': 'How long after that time we wait before alerting your contacts (5-30).',
            'contacts': 'You need at least one contact to start the trip.',
            'notes': 'Optional. Route, transport, anything useful.',
        }
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'e.g. Night bus home'}),
            'expected_arrival': forms.DateTimeInput(attrs={'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M'),
            'contacts': forms.CheckboxSelectMultiple,
            'notes': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Anything your contacts should know'}),
        }
        error_messages = {
            'title': {'required': 'Please give your trip a name.'},
            'expected_arrival': {
                'required': 'Please say when you expect to arrive.',
                'invalid': 'Enter a valid date and time.',
            },
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.fields['expected_arrival'].input_formats = ['%Y-%m-%dT%H:%M']
        self.fields['destination'].empty_label = 'No destination'
        if user is not None:
            self.fields['destination'].queryset = SafeLocation.objects.filter(
                Q(owner=user) | Q(is_public=True, is_verified=True)
            )
            self.fields['contacts'].queryset = TrustedContact.objects.filter(owner=user)
            if not self.instance.pk:
                self.fields['grace_minutes'].initial = user.profile.default_grace_minutes

    def clean_expected_arrival(self):
        arrival = self.cleaned_data['expected_arrival']
        if arrival <= timezone.now():
            raise forms.ValidationError('The expected arrival must be in the future.')
        return arrival


class CheckInForm(forms.ModelForm):
    class Meta:
        model = CheckIn
        fields = ('note',)
        labels = {'note': 'Note (optional)'}
        widgets = {'note': forms.TextInput(attrs={'placeholder': 'e.g. Changed buses, all fine'})}