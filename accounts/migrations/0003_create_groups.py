from django.db import migrations

GROUP_NAMES = ('Users', 'Moderators')


def create_groups(apps, schema_editor):
    Group = apps.get_model('auth', 'Group')
    for name in GROUP_NAMES:
        Group.objects.get_or_create(name=name)


def delete_groups(apps, schema_editor):
    Group = apps.get_model('auth', 'Group')
    Group.objects.filter(name__in=GROUP_NAMES).delete()


def backfill_profiles(apps, schema_editor):
    User = apps.get_model('accounts', 'User')
    Profile = apps.get_model('accounts', 'Profile')
    for user in User.objects.filter(profile__isnull=True):
        Profile.objects.create(user=user, display_name=user.username)

class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0002_profile'),
    ]

    operations = [
        migrations.RunPython(create_groups, delete_groups),
        migrations.RunPython(backfill_profiles, migrations.RunPython.noop),
    ]
