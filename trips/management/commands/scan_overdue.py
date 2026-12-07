from django.core.management.base import BaseCommand

from trips.tasks import scan_overdue_trips


class Command(BaseCommand):
    help = 'Check for overdue trips now (use this when Celery beat is not running).'

    def handle(self, *args, **options):
        summary = scan_overdue_trips()
        self.stdout.write(self.style.SUCCESS(
            f"Reminded {summary['reminded']} trip(s), escalated {summary['escalated']} trip(s)."
        ))