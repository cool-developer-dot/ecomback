"""
Django management command to generate a secure secret key.
"""
from django.core.management.base import BaseCommand
from django.core.management.utils import get_random_secret_key


class Command(BaseCommand):
    help = 'Generate a secure Django secret key'

    def add_arguments(self, parser):
        parser.add_argument(
            '--length',
            type=int,
            default=50,
            help='Length of the secret key (default: 50)'
        )
        parser.add_argument(
            '--format',
            choices=['raw', 'env'],
            default='raw',
            help='Output format (default: raw)'
        )

    def handle(self, *args, **options):
        length = options['length']
        output_format = options['format']
        
        # Generate a secure secret key
        secret_key = get_random_secret_key()
        
        if output_format == 'env':
            self.stdout.write(
                self.style.SUCCESS(f'DJANGO_SECRET_KEY={secret_key}')
            )
        else:
            self.stdout.write(
                self.style.SUCCESS(secret_key)
            )
        
        self.stdout.write(
            self.style.WARNING(
                '\n⚠️  Keep this secret key secure and never commit it to version control!'
            )
        )
