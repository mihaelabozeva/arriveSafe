from django.test import SimpleTestCase

from core.templatetags.core_extras import mask_phone


class MaskPhoneFilterTests(SimpleTestCase):
    def test_masks_everything_except_the_last_four_characters(self):
        self.assertEqual(mask_phone('+359881234567'), '*********4567')

    def test_short_and_empty_values_are_safe(self):
        self.assertEqual(mask_phone('123'), '123')
        self.assertEqual(mask_phone(''), '')


class ErrorPageTests(SimpleTestCase):
    def test_unknown_address_uses_the_custom_404_page(self):
        response = self.client.get('/this-page-does-not-exist/')
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, '404.html')