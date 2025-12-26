from django.contrib import admin
from .models import SiteSettings, HeroImage, PageView

@admin.register(PageView)
class PageViewAdmin(admin.ModelAdmin):
    list_display = ('path', 'user', 'ip_address', 'timestamp', 'product')
    list_filter = ('timestamp', 'product')
    search_fields = ('path', 'ip_address', 'user_agent', 'session_key')
    readonly_fields = ('timestamp',)


class HeroImageInline(admin.TabularInline):
    """Inline admin for managing hero images in SiteSettings."""
    model = HeroImage
    extra = 1
    fields = ('image', 'title', 'subtitle', 'button_text', 'button_link', 'is_active', 'order')
    ordering = ('order', 'created_at')


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    """Admin configuration for SiteSettings."""
    inlines = [HeroImageInline]
    fieldsets = (
        ('Basic Information', {
            'fields': ('site_name', 'site_tagline', 'site_description', 'site_keywords', 'logo', 'favicon')
        }),
        ('Contact Information', {
            'fields': ('contact_email', 'contact_phone', 'contact_phone_2', 'whatsapp_number', 'address', 'google_maps_embed')
        }),
        ('Business Hours', {
            'fields': ('business_hours',)
        }),
        ('Social Media Links', {
            'fields': ('facebook_url', 'instagram_url', 'twitter_url', 'tiktok_url', 'youtube_url', 'linkedin_url')
        }),
        ('Hero Section Settings', {
            'fields': ('hero_title', 'hero_subtitle', 'hero_button_text', 'hero_button_link', 'hero_image'),
            'description': 'Note: Single hero_image is deprecated. Use Hero Images section below for multiple images.'
        }),
        ('Announcement Bar', {
            'fields': ('announcement_enabled', 'announcement_text', 'announcement_link', 'announcement_bg_color')
        }),
        ('Shipping Settings', {
            'fields': ('default_shipping_cost', 'free_shipping_threshold', 'express_shipping_cost')
        }),
        ('Order Settings', {
            'fields': ('min_order_amount', 'low_stock_threshold')
        }),
        ('Email Notifications', {
            'fields': ('order_notification_email', 'send_order_confirmation', 'send_shipping_updates')
        }),
        ('Footer Content', {
            'fields': ('footer_about', 'footer_copyright')
        }),
        ('Analytics & Tracking', {
            'fields': ('google_analytics_id', 'facebook_pixel_id')
        }),
        ('SEO', {
            'fields': ('canonical_domain', 'robots_index')
        }),
        ('Maintenance Mode', {
            'fields': ('maintenance_mode', 'maintenance_message')
        }),
        ('PWA Settings', {
            'fields': ('pwa_enabled', 'pwa_name', 'pwa_short_name', 'pwa_theme_color', 'pwa_background_color', 'pwa_icon_192', 'pwa_icon_512')
        }),
    )
    
    def has_add_permission(self, request):
        """Prevent creation of multiple SiteSettings instances."""
        return not SiteSettings.objects.exists()
    
    def has_delete_permission(self, request, obj=None):
        """Prevent deletion of SiteSettings."""
        return False
