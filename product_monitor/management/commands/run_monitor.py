from django.core.management.base import BaseCommand
from django.utils import timezone
from product_monitor.engine import MonitoringEngine
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Run product monitoring to check prices and stock on supplier sites'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--force',
            action='store_true',
            help='Force run even if auto-run is disabled',
        )
        parser.add_argument(
            '--product-ids',
            type=str,
            help='Comma-separated list of product IDs to check',
        )
        parser.add_argument(
            '--verbose',
            action='store_true',
            help='Verbose output',
        )
    
    def handle(self, *args, **options):
        """Execute the monitoring command."""
        engine = MonitoringEngine()
        
        if options['product_ids']:
            # Check specific products
            try:
                product_ids = [int(id.strip()) for id in options['product_ids'].split(',')]
                results = engine.check_now(product_ids=product_ids)
            except ValueError:
                self.stdout.write(
                    self.style.ERROR('Invalid product IDs. Must be comma-separated integers.')
                )
                return
        else:
            # Run full monitoring
            results = engine.run_monitoring(force_run=options['force'])
        
        # Output results
        if results['success']:
            self.stdout.write(self.style.SUCCESS(f"✓ {results['message']}"))
            
            if options['verbose'] or results['changes_detected'] > 0:
                self.stdout.write("\n--- Summary ---")
                self.stdout.write(f"Products checked: {results['products_checked']}")
                self.stdout.write(f"Products found: {results['products_found']}")
                self.stdout.write(f"Products not found: {results['products_not_found']}")
                self.stdout.write(f"Changes detected: {results['changes_detected']}")
                
                if results.get('errors'):
                    self.stdout.write("\n--- Errors ---")
                    for error in results.get('errors'):
                        self.stdout.write(self.style.ERROR(f"  • {error}"))
        else:
            self.stdout.write(self.style.ERROR(f"✗ {results['message']}"))
            if results.get('errors'):
                for error in results.get('errors'):
                    self.stdout.write(self.style.ERROR(f"  • {error}"))
