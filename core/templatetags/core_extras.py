from django import template

register = template.Library()


@register.filter
def mask_phone(value):
    """Show only the last 4 characters of a phone number: +359 88 123 4567 -> ***********4567."""
    if not value:
        return ''
    value = str(value)
    if len(value) <= 4:
        return value
    return '*' * (len(value) - 4) + value[-4:]