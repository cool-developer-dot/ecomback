from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils.text import slugify
from backend.models import Category
import os


class Command(BaseCommand):
    help = 'Seeds initial admin user and core categories'

    def handle(self, *args, **options):
        User = get_user_model()

        admin_email = os.getenv('INIT_ADMIN_EMAIL', 'admin@example.com')
        admin_username = os.getenv('INIT_ADMIN_USERNAME', 'admin')
        admin_password = os.getenv('INIT_ADMIN_PASSWORD', 'ChangeMeNow!123')

        if not User.objects.filter(username=admin_username).exists():
            User.objects.create_superuser(
                username=admin_username,
                email=admin_email,
                password=admin_password,
            )
            self.stdout.write(self.style.SUCCESS('Created admin user'))
        else:
            self.stdout.write('Admin user already exists')

        categories = ["Men's", "Women's", 'Child Items', 'Accessories']
        created = 0
        for name in categories:
            slug = slugify(name)
            _, was_created = Category.objects.get_or_create(name=name, defaults={'slug': slug})
            if was_created:
                created += 1
        self.stdout.write(self.style.SUCCESS(f'Seeded {created} categories'))

