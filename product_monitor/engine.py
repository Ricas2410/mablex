import logging
import time
from datetime import timedelta
from django.utils import timezone
from django.db import transaction
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from decimal import Decimal
from concurrent.futures import ThreadPoolExecutor, as_completed
from .models import SupplierProduct, MonitorLog, MonitorSettings
from shop.models import Product

logger = logging.getLogger(__name__)

# Try to import optimized scrapers first, fall back to browser-based, then requests-based
try:
    from .scrapers_optimized import scrape_jumia_optimized as scrape_jumia, scrape_temu_optimized as scrape_temu
    OPTIMIZED_SCRAPING_AVAILABLE = True
    logger.info("Optimized scraping with fallbacks enabled")
except ImportError:
    logger.warning("Optimized scrapers not available, trying browser-based")
    try:
        from .scrapers_browser import scrape_jumia_browser as scrape_jumia, scrape_temu_browser as scrape_temu
        BROWSER_SCRAPING_AVAILABLE = True
        logger.info("Browser-based scraping enabled (Playwright)")
    except ImportError as e:
        logger.warning(f"Browser scraping not available, falling back to requests: {e}")
        from .scrapers import scrape_jumia, scrape_temu
        BROWSER_SCRAPING_AVAILABLE = False


class MonitoringEngine:
    """Core engine for product monitoring."""
    
    def __init__(self):
        self.settings = MonitorSettings.get_settings()
    
    def run_monitoring(self, force_run=False, product_ids=None):
        """
        Run monitoring for all active products or specific products.
        
        Args:
            force_run (bool): Force run even if auto_run is disabled
            product_ids (list): List of specific product IDs to monitor
            
        Returns:
            dict: Results of the monitoring run
        """
        results = {
            'success': True,
            'message': '',
            'products_checked': 0,
            'products_found': 0,
            'products_not_found': 0,
            'changes_detected': 0,
        }
        
        # Check if auto-run is enabled
        if not force_run and not self.settings.auto_run_enabled:
            results['message'] = 'Auto-run is disabled'
            return results
        
        # Get products to monitor
        if product_ids:
            products = SupplierProduct.objects.filter(id__in=product_ids, is_active=True)
        else:
            products = SupplierProduct.objects.filter(is_active=True)
        
        if not products.exists():
            results['message'] = 'No products to monitor'
            return results
        
        # Initialize progress tracking
        self.settings.is_running = True
        self.settings.current_progress = 0
        self.settings.total_products = products.count()
        self.settings.progress_percentage = 0.0
        self.settings.save()
        
        logger.info(f"Starting monitoring run for {products.count()} products")

        success_count = 0
        failure_count = 0

        # Use concurrent processing for faster monitoring
        # Allow a bit more parallelism (up to 8) while avoiding bans
        max_workers = min(8, products.count())

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit all tasks
            future_to_product = {
                executor.submit(self._check_product, product): product
                for product in products
            }

            # Process results as they complete
            for i, future in enumerate(as_completed(future_to_product)):
                product = future_to_product[future]
                try:
                    product_result = future.result(timeout=10)  # Reduced timeout for faster execution
                    results['products_checked'] += 1

                    if product_result['found']:
                        results['products_found'] += 1
                    else:
                        results['products_not_found'] += 1

                    if product_result['changes']:
                        results['changes_detected'] += 1

                    success_count += 1

                except Exception as e:
                    logger.error(f"Error checking product {product.product.name}: {e}")
                    failure_count += 1
                    results['products_checked'] += 1

                # Update progress
                self.settings.current_progress = i + 1
                self.settings.progress_percentage = ((i + 1) / products.count()) * 100
                self.settings.save()
                # Clear cache to ensure progress is visible immediately
                from django.core.cache import cache
                cache.delete('monitor_settings')

                # Minimal delay to avoid overwhelming the server
                time.sleep(0.2)  # Fixed small delay for speed
        
        # Reset progress tracking
        self.settings.is_running = False
        self.settings.current_progress = 0
        self.settings.total_products = 0
        self.settings.progress_percentage = 0.0
        
        # Update settings
        message = f"Checked {results['products_checked']} products. "
        message += f"Found: {results['products_found']}, "
        message += f"Not found: {results['products_not_found']}, "
        message += f"Changes: {results['changes_detected']}"
        
        self.settings.update_run_stats(
            success_count=success_count,
            failure_count=failure_count,
            status='success',
            message=message
        )
        
        results['message'] = message
        logger.info(f"Monitoring run completed: {message}")
        
        return results
    
    def _check_product(self, supplier_product):
        """
        Check a single product against its supplier.
        
        Returns:
            dict: Result of the check
        """
        logger.info(f"Starting check for product: {supplier_product.product.name} (ID: {supplier_product.id})")
        
        result = {
            'found': False,
            'changes': False,
            'logs_created': [],
        }
        
        try:
            # Scrape supplier data
            if supplier_product.supplier == 'jumia':
                logger.info(f"Scraping Jumia for: {supplier_product.search_name}")
                scrape_result = scrape_jumia(
                    supplier_product.search_name,
                    self.settings.fuzzy_match_threshold
                )
            elif supplier_product.supplier == 'temu':
                logger.info(f"Scraping Temu for: {supplier_product.search_name}")
                scrape_result = scrape_temu(
                    supplier_product.search_name,
                    self.settings.fuzzy_match_threshold
                )
            else:
                logger.warning(f"Unknown supplier: {supplier_product.supplier}")
                return result
            
            logger.info(f"Scrape result for {supplier_product.product.name}: found={scrape_result.get('found', False)}")
            
            # Check if we found a match
            if scrape_result.get('found', False):
                result['found'] = True
                
                # Update product with scraped data
                old_price = supplier_product.current_price
                old_stock = supplier_product.current_stock
                
                supplier_product.matched_supplier_name = scrape_result.get('matched_name', '')
                supplier_product.current_price = scrape_result.get('price')
                supplier_product.current_stock = scrape_result.get('in_stock', False)
                supplier_product.stock_text = scrape_result.get('stock_text', '')
                supplier_product.supplier_url = scrape_result.get('url', '')
                supplier_product.fuzzy_match_score = scrape_result.get('match_score', 0)
                supplier_product.last_checked_at = timezone.now()
                
                # Check for changes
                if old_price != supplier_product.current_price or old_stock != supplier_product.current_stock:
                    result['changes'] = True
                    logger.info(f"Changes detected for {supplier_product.product.name}: price {old_price}->{supplier_product.current_price}, stock {old_stock}->{supplier_product.current_stock}")
                
                supplier_product.save()
                logger.info(f"Saved updated data for {supplier_product.product.name}")
                
                # Create log entry
                MonitorLog.objects.create(
                    supplier_product=supplier_product,
                    change_type='found',
                    new_price=supplier_product.current_price,
                    new_stock=supplier_product.current_stock,
                    fuzzy_match_score=supplier_product.fuzzy_match_score,
                    notes=f"Found: {supplier_product.matched_supplier_name}"
                )
                logger.info(f"Created MonitorLog for {supplier_product.product.name}")
            else:
                # Product not found
                supplier_product.last_checked_at = timezone.now()
                supplier_product.matched_supplier_name = ''
                supplier_product.supplier_url = ''
                supplier_product.fuzzy_match_score = 0
                supplier_product.save()
                logger.info(f"Product not found: {supplier_product.product.name}")
                
                # Create log entry
                MonitorLog.objects.create(
                    supplier_product=supplier_product,
                    change_type='not_found',
                    notes=f"Product not found on {supplier_product.supplier}"
                )
                logger.info(f"Created not_found MonitorLog for {supplier_product.product.name}")
                
        except Exception as e:
            logger.error(f"Error checking product {supplier_product.product.name}: {e}", exc_info=True)
            # Create error log
            try:
                MonitorLog.objects.create(
                    supplier_product=supplier_product,
                    change_type='not_found',
                    notes=f"Error: {str(e)}"
                )
            except Exception as log_error:
                logger.error(f"Failed to create error log: {log_error}")
        
        return result
    
    def _compare_and_log(self, supplier_product, scrape_result):
        """
        Compare scraped data with stored data and log changes.
        
        Returns:
            list: Created MonitorLog objects
        """
        logs = []
        local_product = supplier_product.product
        
        # Track old values
        old_price = supplier_product.current_price
        old_stock = supplier_product.current_stock
        new_price = scrape_result['price']
        new_stock = scrape_result['in_stock']
        
        price_changed = old_price != new_price and new_price is not None
        stock_changed = old_stock != new_stock
        
        if price_changed or stock_changed:
            # Determine change type
            if price_changed and stock_changed:
                change_type = 'both'
            elif price_changed:
                change_type = 'price'
            else:
                change_type = 'stock'
            
            # Create log
            log = MonitorLog.objects.create(
                supplier_product=supplier_product,
                change_type=change_type,
                old_price=old_price,
                old_stock=old_stock,
                new_price=new_price,
                new_stock=new_stock,
                fuzzy_match_score=scrape_result['match_score'],
                notes=f"Match score: {scrape_result['match_score']}%"
            )
            logs.append(log)
            
            # Auto-update stock if supplier is out of stock
            if new_stock is False and local_product.stock > 0:
                local_product.stock = 0
                local_product.save()
                logger.info(f"Auto-updated stock to 0 for {local_product.name} - supplier out of stock")
        
        return logs
    
    def _send_summary_email(self, results):
        """Send summary email of monitoring results."""
        try:
            # Get recent logs since last email
            since_date = self.settings.last_email_sent_at or (timezone.now() - timedelta(days=self.settings.email_interval_days))
            
            logs = MonitorLog.objects.filter(
                changed_at__gte=since_date
            ).select_related('supplier_product', 'supplier_product__product').order_by('-changed_at')
            
            # Group logs by change type
            grouped_logs = {
                'price': [],
                'stock': [],
                'both': [],
                'not_found': [],
                'found': [],
            }
            
            for log in logs:
                grouped_logs[log.change_type].append(log)
            
            # Prepare email context
            context = {
                'settings': self.settings,
                'results': results,
                'logs': logs,
                'grouped_logs': grouped_logs,
                'since_date': since_date,
            }
            
            # Render email
            subject = f"Product Monitoring Summary - {timezone.now().strftime('%Y-%m-%d')}"
            html_message = render_to_string('product_monitor/email_summary.html', context)
            text_message = render_to_string('product_monitor/email_summary.txt', context)
            
            # Send to recipients
            recipients = self.settings.get_email_recipients_list()
            if recipients:
                send_mail(
                    subject=subject,
                    message=text_message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=recipients,
                    html_message=html_message,
                    fail_silently=False,
                )
                
                # Update last sent time
                self.settings.last_email_sent_at = timezone.now()
                self.settings.save()
                
                logger.info(f"Sent monitoring summary email to {len(recipients)} recipients")
            else:
                logger.warning("No email recipients configured")
                
        except Exception as e:
            logger.error(f"Failed to send summary email: {e}")
    
    def check_now(self, product_ids=None):
        """
        Manually trigger monitoring for specific products or all.
        
        Args:
            product_ids: List of product IDs to check, or None for all
            
        Returns:
            dict: Results
        """
        if product_ids:
            # Check specific products
            supplier_products = SupplierProduct.objects.filter(
                is_active=True,
                product_id__in=product_ids
            )
        else:
            # Check all
            return self.run_monitoring(force_run=True)
        
        results = {
            'success': True,
            'message': '',
            'products_checked': 0,
            'products_found': 0,
            'products_not_found': 0,
            'changes_detected': 0,
            'errors': [],
        }
        
        for sp in supplier_products:
            try:
                result = self._check_product(sp)
                results['products_checked'] += 1
                
                if result['found']:
                    results['products_found'] += 1
                    if result['changes']:
                        results['changes_detected'] += 1
                else:
                    results['products_not_found'] += 1
                    
            except Exception as e:
                logger.error(f"Error checking product {sp.product.name}: {e}")
                results['errors'].append(f"{sp.product.name}: {str(e)}")
        
        results['message'] = f"Manual check completed: {results['products_checked']} products"
        return results


def add_product_to_monitoring(product, supplier='jumia', search_name=None):
    """
    Add a product to monitoring.
    
    Args:
        product: Product instance
        supplier: Supplier to monitor ('jumia' or 'temu')
        search_name: Custom search name (defaults to product name)
    """
    if not search_name:
        search_name = product.name
    
    supplier_product, created = SupplierProduct.objects.get_or_create(
        product=product,
        supplier=supplier,
        defaults={
            'search_name': search_name,
            'is_active': True,
        }
    )
    
    if not created:
        supplier_product.search_name = search_name
        supplier_product.is_active = True
        supplier_product.save()
    
    return supplier_product
