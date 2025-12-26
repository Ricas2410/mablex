from django.db import models
from django.conf import settings
from django.core.cache import cache
from django.utils import timezone
from shop.models import Product
import json


class SupplierProduct(models.Model):
    """Links a local product to a supplier for monitoring."""
    
    SUPPLIER_CHOICES = [
        ('jumia', 'Jumia'),
        ('temu', 'Temu'),
    ]
    
    product = models.ForeignKey('shop.Product', on_delete=models.CASCADE)
    supplier = models.CharField(max_length=20, choices=SUPPLIER_CHOICES)
    search_name = models.CharField(max_length=500, help_text="Name used for searching on supplier site")
    matched_supplier_name = models.CharField(max_length=500, blank=True, null=True)
    supplier_url = models.URLField(max_length=1000, blank=True, null=True)
    current_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    current_stock = models.BooleanField(null=True, blank=True)
    stock_text = models.CharField(max_length=100, blank=True, null=True, help_text="Stock text like 'few units left'")
    fuzzy_match_score = models.IntegerField(null=True, blank=True, help_text="Match score percentage (0-100)")
    is_active = models.BooleanField(default=True)
    last_checked_at = models.DateTimeField(null=True, blank=True)
    last_error = models.TextField(blank=True, null=True, help_text="Last error message from scraping")
    consecutive_failures = models.IntegerField(default=0, help_text="Number of consecutive failures")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ('product', 'supplier')
        ordering = ['-updated_at']
        indexes = [
            models.Index(fields=['supplier', 'is_active']),
            models.Index(fields=['last_checked_at']),
        ]
    
    def __str__(self):
        return f"{self.product.name} - {self.get_supplier_display()}"
    
    @property
    def is_found(self):
        """Check if product was found on supplier site."""
        return self.matched_supplier_name and self.fuzzy_match_score >= 90


class MonitorLog(models.Model):
    """Logs all changes detected during monitoring."""
    
    CHANGE_TYPES = [
        ('price', 'Price Change'),
        ('stock', 'Stock Change'),
        ('both', 'Price & Stock Change'),
        ('not_found', 'Product Not Found'),
        ('found', 'Product Found'),
    ]
    
    supplier_product = models.ForeignKey(
        SupplierProduct,
        on_delete=models.CASCADE,
        related_name='logs'
    )
    
    change_type = models.CharField(
        max_length=10,
        choices=CHANGE_TYPES
    )
    
    # Old values
    old_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True
    )
    
    old_stock = models.BooleanField(
        null=True,
        blank=True
    )
    
    # New values
    new_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True
    )
    
    new_stock = models.BooleanField(
        null=True,
        blank=True
    )
    
    # Additional data
    price_difference = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Price difference (new - old)"
    )
    
    price_percentage_change = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Percentage change in price"
    )
    
    fuzzy_match_score = models.IntegerField(
        null=True,
        blank=True,
        help_text="Match score if product was newly found"
    )
    
    notes = models.TextField(
        blank=True,
        help_text="Additional notes about the change"
    )
    
    changed_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-changed_at']
        indexes = [
            models.Index(fields=['supplier_product', 'changed_at']),
            models.Index(fields=['change_type', 'changed_at']),
        ]
    
    def __str__(self):
        return f"{self.supplier_product} - {self.get_change_type_display()} at {self.changed_at}"
    
    def save(self, *args, **kwargs):
        # Calculate price differences if both prices exist
        if self.old_price and self.new_price and self.old_price != self.new_price:
            self.price_difference = self.new_price - self.old_price
            self.price_percentage_change = ((self.new_price - self.old_price) / self.old_price) * 100
        super().save(*args, **kwargs)


class MonitorSettings(models.Model):
    """Singleton model for monitoring configuration."""
    
    # Email settings
    email_enabled = models.BooleanField(
        default=False,
        help_text="Enable summary email notifications"
    )
    
    email_interval_days = models.PositiveIntegerField(
        default=7,
        help_text="Send summary email every X days"
    )
    
    email_recipients = models.TextField(
        blank=True,
        help_text="Comma-separated email addresses for notifications"
    )
    
    last_email_sent_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Last time summary email was sent"
    )
    
    # Monitoring settings
    auto_run_enabled = models.BooleanField(
        default=True,
        help_text="Enable automatic monitoring runs"
    )
    
    check_interval_hours = models.PositiveIntegerField(
        default=12,
        help_text="Run monitoring every X hours (if auto-run is enabled)"
    )
    
    fuzzy_match_threshold = models.IntegerField(
        default=90,
        help_text="Minimum fuzzy match score (0-100)"
    )
    
    rate_limit_delay = models.FloatField(
        default=1.0,
        help_text="Delay between requests in seconds"
    )
    
    # Progress tracking
    is_running = models.BooleanField(
        default=False,
        help_text="Whether a monitoring run is currently in progress"
    )
    
    current_progress = models.PositiveIntegerField(
        default=0,
        help_text="Current progress (number of products processed)"
    )
    
    total_products = models.PositiveIntegerField(
        default=0,
        help_text="Total number of products to process in current run"
    )
    
    progress_percentage = models.FloatField(
        default=0.0,
        help_text="Progress percentage (0-100)"
    )
    
    # Logging
    last_run_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Last time monitoring was run"
    )
    
    RUN_STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('success', 'Success'),
        ('error', 'Error'),
        ('partial', 'Partial')
    ]
    
    last_run_status = models.CharField(
        max_length=20,
        choices=RUN_STATUS_CHOICES,
        default='pending',
        help_text="Status of the last monitoring run"
    )
    
    last_run_message = models.TextField(
        blank=True,
        help_text="Message from the last monitoring run"
    )
    
    # Statistics
    total_products_monitored = models.PositiveIntegerField(
        default=0,
        help_text="Total number of products being monitored"
    )
    
    successful_checks_today = models.PositiveIntegerField(
        default=0,
        help_text="Number of successful checks today"
    )
    
    failed_checks_today = models.PositiveIntegerField(
        default=0,
        help_text="Number of failed checks today"
    )
    
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Monitor Settings'
        verbose_name_plural = 'Monitor Settings'
    
    def __str__(self):
        return 'Monitor Settings'
    
    def save(self, *args, **kwargs):
        # Ensure only one instance exists
        self.pk = 1
        super().save(*args, **kwargs)
        # Clear cache when settings are updated
        cache.delete('monitor_settings')
    
    @classmethod
    def get_settings(cls):
        """Get cached settings or create default instance."""
        settings = cache.get('monitor_settings')
        if settings is None:
            settings, created = cls.objects.get_or_create(pk=1)
            cache.set('monitor_settings', settings, 3600)  # Cache for 1 hour
        return settings
    
    def should_send_email(self):
        """Check if it's time to send summary email."""
        if not self.email_enabled:
            return False
        
        if not self.last_email_sent_at:
            return True
        
        days_since_last = (timezone.now() - self.last_email_sent_at).days
        return days_since_last >= self.email_interval_days
    
    def get_email_recipients_list(self):
        """Get list of email recipients."""
        if not self.email_recipients:
            return []
        
        recipients = []
        for email in self.email_recipients.split(','):
            email = email.strip()
            if email:
                recipients.append(email)
        return recipients
    
    def update_run_stats(self, success_count, failure_count, status='success', message=''):
        """Update statistics after a monitoring run."""
        self.last_run_at = timezone.now()
        self.last_run_status = status
        self.last_run_message = message
        
        # Reset daily counters if it's a new day
        if self.last_run_at and self.last_run_at.date() != timezone.now().date():
            self.successful_checks_today = 0
            self.failed_checks_today = 0
        
        self.successful_checks_today += success_count
        self.failed_checks_today += failure_count
        self.save()
        
        # Clear cache
        cache.delete('monitor_settings')
