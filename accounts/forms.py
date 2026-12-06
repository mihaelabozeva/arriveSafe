import re

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.core.files.uploadedfile import UploadedFile

from accounts.models import Profile


class RegisterForm(UserCreationForm):
    display_name = forms.CharField(
        max_length=150,
        label='Your name',
        help_text='This is the name your contacts will see in alerts.',
        widget=forms.TextInput(attrs={'placeholder': 'e.g. Maria Ivanova'}),
    )

    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ('username', 'email')
        labels = {
            'username': 'Username',
            'email': 'Email address',
        }
        widgets = {
            'username': forms.TextInput(attrs={'placeholder': 'Choose a username'}),
            'email': forms.EmailInput(attrs={'placeholder': 'you@example.com'}),
        }
        error_messages = {
            'email': {'unique': 'An account with this email already exists.'},
        }

    field_order = ['username', 'email', 'display_name', 'password1', 'password2']

    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit:
            # The signal already created the profile; update the name the person typed.
            Profile.objects.filter(user=user).update(display_name=self.cleaned_data['display_name'])
        return user


class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ('display_name', 'avatar', 'phone_number', 'home_city', 'default_grace_minutes')
        labels = {
            'display_name': 'Display name',
            'avatar': 'Profile picture',
            'phone_number': 'Phone number',
            'home_city': 'Home city',
            'default_grace_minutes': 'Default grace period (minutes)',
        }
        help_texts = {
            'display_name': 'Shown to your contacts in alerts and on the share page.',
            'avatar': 'Optional - JPG or PNG, up to 2 MB.',
            'phone_number': 'Optional - Include the country code, e.g. +359 88 123 4567.',
            'default_grace_minutes': 'Used as the starting value for new trips (5-30).',
        }
        widgets = {
            'display_name': forms.TextInput(attrs={'placeholder': 'e.g. Maria Ivanova'}),
            'phone_number': forms.TextInput(attrs={'placeholder': '+359 88 123 4567'}),
            'home_city': forms.TextInput(attrs={'placeholder': 'e.g. Plovdiv'}),
        }
        error_messages = {
            'display_name': {'required': 'Please enter the name your contacts will see.'},
        }

    def clean_phone_number(self):
        phone = self.cleaned_data['phone_number'].strip()
        if phone and not re.fullmatch(r'\+?[0-9 ]{6,20}', phone):
            raise forms.ValidationError('Enter a valid phone number, e.g. +359 88 123 4567.')
        return phone

    def clean_avatar(self):
        avatar = self.cleaned_data.get('avatar')
        if isinstance(avatar, UploadedFile) and avatar.size > 2 * 1024 * 1024:
            raise forms.ValidationError('The picture is too large. Maximum size is 2 MB.')
        return avatar