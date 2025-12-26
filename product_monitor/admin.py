from django.contrib import admin
from .models import SupplierProduct, MonitorLog, MonitorSettings


@admin.register(SupplierProduct)
class SupplierProductAdmin(admin.ModelAdmin):
    list_display = ['product', 'supplier', 'matched_supplier_name', 'current_price', 'current_stock', 'is_active', 'last_checked_at']
    list_filter = ['supplier', 'is_active', 'last_checked_at']
    search_fields = ['product__name', 'matched_supplier_name', 'search_name']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-updated_at']
    
    fieldsets = (
        ('Product Information', {
            'fields': ('product', 'supplier', 'search_name', 'is_active')
        }),
        ('Supplier Match', {
            'fields': ('matched_supplier_name', 'supplier_url', 'fuzzy_match_score')
        }),
        ('Current Data', {
            'fields': ('current_price', 'current_stock', 'stock_text')
        }),
        ('Status', {
            'fields': ('last_checked_at', 'last_error', 'consecutive_failures')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )


@admin.register(MonitorLog)
class MonitorLogAdmin(admin.ModelAdmin):
    list_display = ['supplier_product', 'change_type', 'old_price', 'new_price', 'price_difference', 'changed_at']
    list_filter = ['change_type', 'changed_at', 'supplier_product__supplier']
    search_fields = ['supplier_product__product__name', 'notes']
    readonly_fields = ['changed_at', 'price_difference', 'price_percentage_change']
    ordering = ['-changed_at']
    
    def has_add_permission(self, request):
        return False  # Logs should only be created programmatically


@admin.register(MonitorSettings)
class MonitorSettingsAdmin(admin.ModelAdmin):
    list_display = ['email_enabled', 'auto_run_enabled', 'last_run_status', 'last_run_at']
    readonly_fields = ['last_email_sent_at', 'is_running', 'current_progress', 'total_products', 
                      'progress_percentage', 'last_run_at', 'last_run_status', 'last_run_message',
                      'total_products_monitored', 'successful_checks_today', 'failed_checks_today']
    
    fieldsets = (
        ('Email Notifications', {
            'fields': ('email_enabled', 'email_interval_days', 'email_recipients', 'last_email_sent_at')
        }),
        ('Monitoring Settings', {
            'fields': ('auto_run_enabled', 'check_interval_hours', 'fuzzy_match_threshold', 'rate_limit_delay')
        }),
        ('Current Status', {
            'fields': ('is_running', 'current_progress', 'total_products', 'progress_percentage')
        }),
        ('Last Run', {
            'fields': ('last_run_at', 'last_run_status', 'last_run_message')
        }),
        ('Statistics', {
            'fields': ('total_products_monitored', 'successful_checks_today', 'failed_checks_today')
        })
    )
    
    def has_add_permission(self, request):
        # Prevent multiple instances
        return not MonitorSettings.objects.exists()
    
    def has_delete_permission(self, request, obj=None):
        return False
