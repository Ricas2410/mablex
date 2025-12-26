from django.core.management.base import BaseCommand
from django.db import transaction
from shop.models import DeliveryCategory


class Command(BaseCommand):
    help = 'Fix duplicate empty delivery category records and initialize proper categories'

    def handle(self, *args, **options):
        with transaction.atomic():
            # Step 1: Remove invalid records with empty category_type
            invalid_count = DeliveryCategory.objects.filter(
                category_type__in=['', None]
            ).count()
            
            if invalid_count > 0:
                self.stdout.write(
                    self.style.WARNING(f'Found {invalid_count} invalid delivery category record(s)')
                )
                DeliveryCategory.objects.filter(category_type__in=['', None]).delete()
                self.stdout.write(
                    self.style.SUCCESS(f'Deleted {invalid_count} invalid record(s)')
                )
            else:
                self.stdout.write(
                    self.style.SUCCESS('No invalid records found')
                )
            
            # Step 2: Initialize proper delivery categories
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
                        self.style.SUCCESS(f'✓ Created delivery category: {obj.name}')
                    )
                else:
                    self.stdout.write(
                        self.style.WARNING(f'✓ Delivery category already exists: {obj.name}')
                    )
            
            # Step 3: Verify final state
            final_count = DeliveryCategory.objects.count()
            self.stdout.write(
                self.style.SUCCESS(f'\nFinal state: {final_count} delivery categories in database')
            )
            
            # Display all categories
            self.stdout.write('\nCurrent delivery categories:')
            for cat in DeliveryCategory.objects.all():
                self.stdout.write(f'  - {cat.category_type}: {cat.name}')
