from django.test import TestCase
from django.urls import reverse

from contacts.forms import ContactForm, ContactUpdateForm
from contacts.models import TrustedContact
from core.factories import PASSWORD, make_contact, make_user


class ContactFormTests(TestCase):
    def setUp(self):
        self.owner = make_user('maria')
        self.contact = make_contact(self.owner, 'Ivan', 'ivan@example.com')

    def test_duplicate_email_for_same_owner_is_rejected(self):
        form = ContactForm(
            data={'name': 'Ivan 2', 'email': 'IVAN@example.com', 'phone_number': ''}, user=self.owner,
        )
        self.assertFalse(form.is_valid())
        self.assertIn('email', form.errors)

    def test_same_email_is_allowed_for_another_owner(self):
        other = make_user('petar')
        form = ContactForm(
            data={'name': 'Ivan', 'email': 'ivan@example.com', 'phone_number': ''}, user=other,
        )
        self.assertTrue(form.is_valid(), form.errors)

    def test_email_cannot_be_changed_on_update(self):
        form = ContactUpdateForm(
            data={'name': 'Ivan Petrov', 'email': 'hacker@example.com', 'phone_number': ''},
            instance=self.contact, user=self.owner,
        )
        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        self.contact.refresh_from_db()
        self.assertEqual(self.contact.email, 'ivan@example.com')
        self.assertEqual(self.contact.name, 'Ivan Petrov')


class ContactViewTests(TestCase):
    def setUp(self):
        self.owner = make_user('maria')
        self.other = make_user('petar')
        self.contact = make_contact(self.owner, 'Ivan', 'ivan@example.com')
        make_contact(self.other, 'Stranger', 'stranger@example.com')
        self.client.login(username='maria', password=PASSWORD)

    def test_list_shows_only_my_contacts(self):
        response = self.client.get(reverse('contacts:list'))
        self.assertContains(response, 'Ivan')
        self.assertNotContains(response, 'Stranger')

    def test_other_users_contact_gives_404(self):
        self.client.logout()
        self.client.login(username='petar', password=PASSWORD)
        response = self.client.get(reverse('contacts:detail', kwargs={'pk': self.contact.pk}))
        self.assertEqual(response.status_code, 404)

    def test_anonymous_user_is_sent_to_login(self):
        self.client.logout()
        url = reverse('contacts:list')
        response = self.client.get(url)
        self.assertRedirects(response, f"{reverse('accounts:login')}?next={url}")

    def test_create_sets_owner_and_redirects_to_detail(self):
        response = self.client.post(
            reverse('contacts:create'),
            {'name': 'Anna', 'email': 'anna@example.com', 'phone_number': ''},
        )
        contact = TrustedContact.objects.get(email='anna@example.com')
        self.assertEqual(contact.owner, self.owner)
        self.assertRedirects(response, reverse('contacts:detail', kwargs={'pk': contact.pk}))

    def test_delete_removes_the_contact(self):
        response = self.client.post(reverse('contacts:delete', kwargs={'pk': self.contact.pk}))
        self.assertRedirects(response, reverse('contacts:list'))
        self.assertFalse(TrustedContact.objects.filter(pk=self.contact.pk).exists())