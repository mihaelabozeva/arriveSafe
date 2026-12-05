from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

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