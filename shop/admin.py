from django.contrib import admin
from .models import (
    Category, Brand, Product, ProductImage, ProductVariation, Review, 
    Banner, Coupon, SearchQuery, StockNotification, ProductComparison, 
    GiftCard, GiftCardTransaction, Promotion, Advert, HomepageSection,
    SEOContent, DeliveryZone, DeliveryRegion, DeliveryCategory, ZoneDeliveryPrice
)


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1


class ProductVariationInline(admin.TabularInline):
    model = ProductVariation
    extra = 1


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'category_type', 'parent', 'is_active', 'order']
    list_filter = ['category_type', 'is_active', 'parent']
    search_fields = ['name', 'description']
    prepopulated_fields = {'slug': ('name',)}
    ordering = ['order', 'name']


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ['name', 'is_active']
    list_filter = ['is_active']
    search_fields = ['name']
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'sku', 'category', 'delivery_category', 'price', 'stock', 'is_active', 'is_featured']
    list_filter = ['category', 'brand', 'delivery_category', 'is_active', 'is_featured', 'is_trending', 'gender']
    search_fields = ['name', 'sku', 'description']
    prepopulated_fields = {'slug': ('name',)}
    list_editable = ['price', 'stock', 'is_active', 'is_featured']
    inlines = [ProductImageInline, ProductVariationInline]
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = (
        ('Basic Info', {
            'fields': ('name', 'slug', 'sku', 'category', 'brand', 'description', 'short_description')
        }),
        ('Pricing & Stock', {
            'fields': ('price', 'compare_at_price', 'stock', 'low_stock_threshold')
        }),
        ('Delivery', {
            'fields': ('delivery_category',),
            'description': 'Select the delivery category to determine shipping costs for different zones'
        }),
        ('Media', {
            'fields': ('image',)
        }),
        ('Attributes', {
            'fields': ('gender', 'volume_ml', 'material', 'specifications', 'warranty_months', 'available_sizes'),
            'classes': ('collapse',)
        }),
        ('Status', {
            'fields': ('is_active', 'is_featured', 'is_trending')
        }),
        ('SEO', {
            'fields': ('meta_title', 'meta_description'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['product', 'user', 'rating', 'is_approved', 'created_at']
    list_filter = ['rating', 'is_approved', 'is_verified_purchase', 'created_at']
    search_fields = ['product__name', 'user__email', 'title', 'comment']
    list_editable = ['is_approved']
    readonly_fields = ['created_at']


@admin.register(Banner)
class BannerAdmin(admin.ModelAdmin):
    list_display = ['title', 'is_active', 'order']
    list_filter = ['is_active']
    list_editable = ['is_active', 'order']


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ['code', 'discount_type', 'discount_value', 'valid_from', 'valid_until', 'is_active', 'usage_count']
    list_filter = ['discount_type', 'is_active']
    search_fields = ['code']
    readonly_fields = ['usage_count']


@admin.register(SearchQuery)
class SearchQueryAdmin(admin.ModelAdmin):
    list_display = ['query', 'results_count', 'user', 'created_at']
    list_filter = ['created_at']
    search_fields = ['query', 'user__email']
    readonly_fields = ['created_at']
    date_hierarchy = 'created_at'


@admin.register(StockNotification)
class StockNotificationAdmin(admin.ModelAdmin):
    list_display = ['email', 'product', 'notified', 'created_at']
    list_filter = ['notified', 'created_at']
    search_fields = ['email', 'product__name']
    readonly_fields = ['created_at']


@admin.register(GiftCard)
class GiftCardAdmin(admin.ModelAdmin):
    list_display = ['code', 'initial_balance', 'current_balance', 'status', 'recipient_email', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['code', 'recipient_email', 'purchased_by__email']
    readonly_fields = ['code', 'created_at']


@admin.register(GiftCardTransaction)
class GiftCardTransactionAdmin(admin.ModelAdmin):
    list_display = ['gift_card', 'amount', 'balance_after', 'order', 'created_at']
    list_filter = ['created_at']
    search_fields = ['gift_card__code']
    readonly_fields = ['created_at']


@admin.register(Promotion)
class PromotionAdmin(admin.ModelAdmin):
    list_display = ['name', 'promotion_type', 'discount_percentage', 'start_date', 'end_date', 'is_active', 'is_live', 'priority']
    list_filter = ['promotion_type', 'is_active', 'is_recurring', 'start_date', 'end_date']
    search_fields = ['name', 'description']
    prepopulated_fields = {'slug': ('name',)}
    list_editable = ['is_active', 'priority']
    filter_horizontal = ['products', 'categories']
    readonly_fields = ['created_at', 'updated_at']
    date_hierarchy = 'start_date'
    
    fieldsets = (
        ('Basic Info', {
            'fields': ('name', 'slug', 'promotion_type', 'description')
        }),
        ('Discount', {
            'fields': ('discount_percentage',)
        }),
        ('Products', {
            'fields': ('products', 'categories'),
            'description': 'Select products or categories. Products in selected categories will be included.'
        }),
        ('Appearance', {
            'fields': ('banner_image', 'banner_text', 'background_color', 'text_color'),
            'classes': ('collapse',)
        }),
        ('Timing', {
            'fields': ('start_date', 'end_date', 'is_recurring', 'recurring_days')
        }),
        ('Display Options', {
            'fields': ('is_active', 'show_countdown', 'show_popup', 'popup_delay_seconds', 'priority')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Advert)
class AdvertAdmin(admin.ModelAdmin):
    list_display = ['name', 'position', 'size', 'is_active', 'is_live', 'impressions', 'clicks', 'ctr']
    list_filter = ['position', 'size', 'is_active', 'start_date']
    search_fields = ['name', 'alt_text']
    list_editable = ['is_active']
    readonly_fields = ['impressions', 'clicks', 'created_at']
    
    fieldsets = (
        ('Basic Info', {
            'fields': ('name', 'position', 'size')
        }),
        ('Content', {
            'fields': ('image', 'mobile_image', 'link', 'alt_text')
        }),
        ('Popup Settings', {
            'fields': ('show_once_per_session', 'popup_delay_seconds'),
            'classes': ('collapse',),
            'description': 'Only applies when position is "Popup"'
        }),
        ('Timing', {
            'fields': ('start_date', 'end_date')
        }),
        ('Display', {
            'fields': ('is_active', 'priority')
        }),
        ('Analytics', {
            'fields': ('impressions', 'clicks'),
            'classes': ('collapse',)
        }),
    )


@admin.register(HomepageSection)
class HomepageSectionAdmin(admin.ModelAdmin):
    list_display = ['name', 'section_type', 'display_style', 'is_active', 'is_live', 'order', 'products_limit']
    list_filter = ['section_type', 'display_style', 'background_style', 'is_active', 'auto_populate']
    search_fields = ['name', 'subtitle']
    prepopulated_fields = {'slug': ('name',)}
    list_editable = ['is_active', 'order', 'products_limit']
    filter_horizontal = ['products', 'categories', 'brands']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Basic Info', {
            'fields': ('name', 'slug', 'section_type', 'subtitle')
        }),
        ('Appearance', {
            'fields': ('display_style', 'background_style', 'custom_bg_color', 'icon_svg', 'icon_bg_color')
        }),
        ('Products - Manual Selection', {
            'fields': ('products',),
            'description': 'Manually select specific products to display'
        }),
        ('Products - Auto Categories/Brands', {
            'fields': ('categories', 'brands'),
            'description': 'Automatically include products from these categories or brands'
        }),
        ('Products - Auto Populate', {
            'fields': ('auto_populate', 'auto_criteria'),
            'description': 'Automatically populate based on criteria (overrides manual selection)'
        }),
        ('Display Settings', {
            'fields': ('products_limit', 'show_view_all', 'view_all_link')
        }),
        ('Promotional Banner', {
            'fields': ('banner_image', 'banner_mobile_image', 'banner_link', 'banner_position'),
            'classes': ('collapse',)
        }),
        ('Countdown Timer', {
            'fields': ('show_countdown', 'countdown_end_date'),
            'classes': ('collapse',)
        }),
        ('Scheduling', {
            'fields': ('is_active', 'start_date', 'end_date', 'order')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(SEOContent)
class SEOContentAdmin(admin.ModelAdmin):
    list_display = ['page', 'title', 'is_active', 'updated_at']
    list_filter = ['page', 'is_active']
    search_fields = ['title', 'content', 'meta_keywords']
    list_editable = ['is_active']
    
    fieldsets = (
        ('Page', {
            'fields': ('page', 'title')
        }),
        ('Content', {
            'fields': ('content', 'meta_keywords'),
            'description': 'Add keyword-rich content for SEO. Use HTML for formatting.'
        }),
        ('Display Options', {
            'fields': ('show_expanded', 'max_height_collapsed', 'is_active')
        }),
    )


class ZoneDeliveryPriceInline(admin.TabularInline):
    """Inline admin for zone delivery prices by category."""
    model = ZoneDeliveryPrice
    extra = 3  # Show 3 empty rows for small, medium, large categories
    readonly_fields = ['created_at', 'updated_at']
    fields = ['category', 'standard_cost', 'express_cost', 'is_active']


@admin.register(DeliveryZone)
class DeliveryZoneAdmin(admin.ModelAdmin):
    list_display = ['name', 'standard_cost', 'express_cost', 'express_available', 'free_delivery_enabled', 'is_active', 'order']
    list_filter = ['is_active', 'express_available', 'free_delivery_enabled', 'has_pickup_stations']
    search_fields = ['name', 'region__name']
    list_editable = ['is_active', 'order', 'standard_cost', 'express_cost', 'free_delivery_enabled']
    inlines = [ZoneDeliveryPriceInline]
    
    fieldsets = (
        ('Zone Info', {
            'fields': ('region', 'name')
        }),
        ('Standard Delivery', {
            'fields': ('standard_min_days', 'standard_max_days', 'standard_cost')
        }),
        ('Express Delivery', {
            'fields': ('express_available', 'express_min_days', 'express_max_days', 'express_cost')
        }),
        ('Free Delivery', {
            'fields': ('free_delivery_enabled', 'free_delivery_min_amount'),
            'description': 'Enable free delivery when cart subtotal exceeds minimum amount'
        }),
        ('Pickup Stations', {
            'fields': ('has_pickup_stations', 'pickup_station_count'),
            'classes': ('collapse',)
        }),
        ('Status', {
            'fields': ('is_active', 'order')
        }),
    )

@admin.register(DeliveryRegion)
class DeliveryRegionAdmin(admin.ModelAdmin):
    list_display = ['name', 'is_active', 'order']
    list_filter = ['is_active']
    list_editable = ['is_active', 'order']
    search_fields = ['name']


@admin.register(DeliveryCategory)
class DeliveryCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'category_type']
    search_fields = ['name', 'description']
    readonly_fields = ['category_type']
    
    fieldsets = (
        ('Category Info', {
            'fields': ('category_type', 'name', 'description')
        }),
    )


@admin.register(ZoneDeliveryPrice)
class ZoneDeliveryPriceAdmin(admin.ModelAdmin):
    list_display = ['zone', 'category', 'standard_cost', 'express_cost', 'is_active']
    list_filter = ['zone__region', 'zone', 'category', 'is_active']
    search_fields = ['zone__name', 'category__name']
    list_editable = ['standard_cost', 'express_cost', 'is_active']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Zone & Category', {
            'fields': ('zone', 'category')
        }),
        ('Pricing', {
            'fields': ('standard_cost', 'express_cost'),
            'description': 'Leave express_cost blank to use zone default'
        }),
        ('Delivery Times', {
            'fields': ('standard_min_days', 'standard_max_days'),
            'description': 'Leave blank to use zone defaults',
            'classes': ('collapse',)
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )