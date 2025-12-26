"""
Management command to fix PostgreSQL primary key sequences.

This fixes the "duplicate key value violates unique constraint" error
that occurs when the sequence is out of sync with the actual data.
"""

from django.core.management.base import BaseCommand
from django.db import connection


class Command(BaseCommand):
    help = 'Fix PostgreSQL sequences for all tables'

    def handle(self, *args, **options):
        self.stdout.write('Fixing PostgreSQL sequences...\n')
        
        tables_to_fix = [
            'orders_order',
            'orders_orderitem',
            'orders_orderstatushistory',
            'cart_cart',
            'cart_cartitem',
            'cart_abandonedcart',
            'accounts_address',
            'accounts_profile',
            'accounts_loyaltyprogram',
            'accounts_loyaltytransaction',
            'shop_product',
            'shop_category',
            'shop_brand',
            'shop_productimage',
            'shop_productvariation',
            'shop_review',
            'shop_banner',
            'shop_promotion',
            'shop_advert',
            'shop_homepagesection',
            'shop_searchquery',
            'shop_stocknotification',
            'shop_productcomparison',
            'shop_seocontent',
            'dashboard_sitesettings',
            'dashboard_heroimage',
        ]
        
        with connection.cursor() as cursor:
            for table in tables_to_fix:
                try:
                    # Get the maximum ID from the table
                    cursor.execute(f"SELECT MAX(id) FROM {table}")
                    max_id = cursor.fetchone()[0]
                    
                    if max_id is not None:
                        # Set the sequence to max_id + 1
                        sequence_name = f"{table}_id_seq"
                        cursor.execute(f"SELECT setval('{sequence_name}', {max_id + 1}, false)")
                        self.stdout.write(
                            self.style.SUCCESS(f'  ✓ {table}: sequence set to {max_id + 1}')
                        )
                    else:
                        self.stdout.write(f'  - {table}: no data, skipping')
                        
                except Exception as e:
                    self.stdout.write(
                        self.style.WARNING(f'  ✗ {table}: {str(e)}')
                    )
        
        self.stdout.write(self.style.SUCCESS('\nSequences fixed successfully!'))
