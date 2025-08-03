from django.core.management.base import BaseCommand
from loans.tasks import ingest_all_data

class Command(BaseCommand):
    help = 'Ingest customer and loan data using background tasks'

    def handle(self, *args, **options):
        self.stdout.write('Scheduling data ingestion tasks...')
        
        # Start the chained ingestion workflow (customers -> loans)
        result = ingest_all_data.delay()
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Data ingestion workflow started with ID: {result.id}\n'
                'Tasks are running in background. Check Celery logs for progress.'
            )
        )