from django.core.management.base import BaseCommand
from shop.models import DeliveryCategory


class Command(BaseCommand):
    help = 'Initialize default delivery categories'

    def handle(self, *args, **options):
        categories = [
            {
                'category_type': 'small',
                'name': 'Small (shoes, dresses, phones)',
                'description': 'Lightweight items like shoes, dresses, phones, accessories'
            },
            {
                'category_type': 'medium',
                'name': 'Medium (microwaves, fans)',
                'description': 'Medium-sized items like microwaves, fans, speakers, tablets'
            },
            {
                'category_type': 'large',
                'name': 'Large (fridges, washing machines)',
                'description': 'Large items like fridges, washing machines, furniture, TVs'
            },
        ]

        for cat_data in categories:
            obj, created = DeliveryCategory.objects.get_or_create(
                category_type=cat_data['category_type'],
                defaults={
                    'name': cat_data['name'],
                    'description': cat_data['description']
                }
            )
            if created:
                self.stdout.write(
                    self.style.SUCCESS(f'Created delivery category: {obj.name}')
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f'Delivery category already exists: {obj.name}')
                )
