from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import (User, Address, Wishlist, NewsletterSubscriber, LoyaltyProgram, 
                     LoyaltyTransaction, Notification, RewardProduct, RewardSettings, RewardCoupon)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ['email', 'first_name', 'last_name', 'is_active', 'is_staff', 'date_joined']
    list_filter = ['is_active', 'is_staff', 'is_superuser', 'date_joined']
    search_fields = ['email', 'first_name', 'last_name', 'phone']
    ordering = ['-date_joined']
    
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Personal Info', {'fields': ('first_name', 'last_name', 'phone')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Important Dates', {'fields': ('last_login',), 'classes': ('collapse',)}),
    )
    
    readonly_fields = ['last_login', 'date_joined']
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'first_name', 'last_name', 'password1', 'password2'),
        }),
    )


@admin.register(Address)
class AddressAdmin(admin.ModelAdmin):
    list_display = ['user', 'full_name', 'city', 'region', 'address_type', 'is_default']
    list_filter = ['address_type', 'region', 'is_default']
    search_fields = ['user__email', 'full_name', 'city', 'address_line_1']


@admin.register(Wishlist)
class WishlistAdmin(admin.ModelAdmin):
    list_display = ['user', 'product', 'added_at']
    list_filter = ['added_at']
    search_fields = ['user__email', 'product__name']


@admin.register(NewsletterSubscriber)
class NewsletterSubscriberAdmin(admin.ModelAdmin):
    list_display = ['email', 'is_active', 'subscribed_at']
    list_filter = ['is_active', 'subscribed_at']
    search_fields = ['email']


class LoyaltyTransactionInline(admin.TabularInline):
    model = LoyaltyTransaction
    extra = 0
    readonly_fields = ['created_at']


@admin.register(LoyaltyProgram)
class LoyaltyProgramAdmin(admin.ModelAdmin):
    list_display = ['user', 'points', 'lifetime_points', 'tier', 'referral_code', 'referral_count']
    list_filter = ['tier', 'created_at']
    search_fields = ['user__email', 'referral_code']
    readonly_fields = ['referral_code', 'created_at', 'updated_at']
    inlines = [LoyaltyTransactionInline]


@admin.register(LoyaltyTransaction)
class LoyaltyTransactionAdmin(admin.ModelAdmin):
    list_display = ['loyalty', 'transaction_type', 'points', 'reason', 'created_at']
    list_filter = ['transaction_type', 'created_at']
    search_fields = ['loyalty__user__email', 'reason']
    readonly_fields = ['created_at']


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['user', 'notification_type', 'title', 'is_read', 'email_sent', 'created_at']
    list_filter = ['notification_type', 'is_read', 'email_sent', 'created_at']
    search_fields = ['user__email', 'title', 'message']
    readonly_fields = ['created_at']
    list_editable = ['is_read']

@admin.register(RewardProduct)
class RewardProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'reward_type', 'points_required', 'is_active', 'redeemed_count', 'max_redemptions']
    list_filter = ['reward_type', 'is_active', 'created_at']
    search_fields = ['name', 'description']
    readonly_fields = ['redeemed_count', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'description', 'reward_type', 'points_required', 'image')
        }),
        ('Reward Details', {
            'fields': ('discount_amount', 'discount_percentage', 'free_delivery_value', 'voucher_amount', 'product', 'quantity')
        }),
        ('Availability', {
            'fields': ('is_active', 'max_redemptions', 'redeemed_count')
        }),
        ('Dates', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(RewardSettings)
class RewardSettingsAdmin(admin.ModelAdmin):
    fieldsets = (
        ('Points Earning Rates', {
            'fields': ('points_per_rupee', 'bonus_points_multiplier')
        }),
        ('Referral Settings', {
            'fields': ('referral_signup_bonus', 'referral_purchase_bonus', 'referral_purchase_multiplier')
        }),
        ('Tier Configuration', {
            'fields': ('silver_threshold', 'gold_threshold', 'platinum_threshold')
        }),
        ('Tier Discounts', {
            'fields': ('bronze_discount', 'silver_discount', 'gold_discount', 'platinum_discount')
        }),
        ('Tier Multipliers', {
            'fields': ('bronze_multiplier', 'silver_multiplier', 'gold_multiplier', 'platinum_multiplier')
        }),
        ('Other Bonuses & Settings', {
            'fields': ('review_points', 'birthday_bonus', 'points_expiration_days', 'max_points')
        }),
    )
    
    def has_add_permission(self, request):
        """Allow only one settings object."""
        return not RewardSettings.objects.exists()
    
    def has_delete_permission(self, request, obj=None):
        """Prevent deletion of settings."""
        return False


@admin.register(RewardCoupon)
class RewardCouponAdmin(admin.ModelAdmin):
    list_display = ['coupon_code', 'user', 'reward_product', 'status', 'points_redeemed', 'redeemed_at']
    list_filter = ['status', 'redeemed_at', 'used_at']
    search_fields = ['coupon_code', 'user__email']
    readonly_fields = ['coupon_code', 'redeemed_at', 'user', 'reward_product', 'points_redeemed']
    
    def has_add_permission(self, request):
        """Prevent manual creation; coupons are created through redemption."""
        return False