import re

from django import forms

from contacts.models import TrustedContact


class ContactForm(forms.ModelForm):
    class Meta:
        model = TrustedContact
        exclude = ('owner', 'is_confirmed')
        labels = {
            'name': 'Full name',
            'email': 'Email address',
            'phone_number': 'Phone number',
        }
        help_texts = {
            'email': 'Alerts about your trips are sent to this address.',
            'phone_number': 'Optional - include the country code, e.g. +359 88 123 4567.',
        }
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'e.g. Ivan Petrov'}),
            'email': forms.EmailInput(attrs={'placeholder': 'ivan@example.com'}),
            'phone_number': forms.TextInput(attrs={'placeholder': '+359 88 123 4567'}),
        }
        error_messages = {
            'name': {'required': 'Please enter a name for your contact.'},
            'email': {
                'required': 'An email address is needed to alert this person.',
                'invalid': 'That does not look like a valid email address.',
            },
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if self.user is not None:
            duplicate = (
                TrustedContact.objects
                .filter(owner=self.user, email__iexact=email)
                .exclude(pk=self.instance.pk)
                .exists()
            )
            if duplicate:
                raise forms.ValidationError('You already have a contact with this email.')
        return email

    def clean_phone_number(self):
        phone = self.cleaned_data['phone_number'].strip()
        if phone and not re.fullmatch(r'\+?[0-9 ]{6,20}', phone):
            raise forms.ValidationError('Enter a valid phone number, e.g. +359 88 123 4567.')
        return phone


class ContactUpdateForm(ContactForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email'].disabled = True
        self.fields['email'].help_text = (
            'The email cannot be changed. Delete this contact and add a new one instead.'
        )