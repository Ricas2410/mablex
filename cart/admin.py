from django.contrib import admin
from .models import Cart, CartItem, AbandonedCart


class CartItemInline(admin.TabularInline):
    model = CartItem
    extra = 0
    readonly_fields = ['unit_price', 'total_price']


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'session_key', 'items_count', 'subtotal', 'created_at']
    list_filter = ['created_at']
    search_fields = ['user__email', 'session_key']
    inlines = [CartItemInline]
    readonly_fields = ['created_at', 'updated_at']


@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = ['cart', 'product', 'variation', 'quantity', 'unit_price', 'total_price']
    list_filter = ['added_at']
    search_fields = ['product__name', 'cart__user__email']


@admin.register(AbandonedCart)
class AbandonedCartAdmin(admin.ModelAdmin):
    list_display = ['email', 'status', 'cart_value', 'discount_percentage', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['email', 'recovery_token']
    readonly_fields = ['recovery_token', 'created_at', 'updated_at']
    fieldsets = (
        ('Cart Info', {'fields': ('cart', 'email', 'status')}),
        ('Recovery', {'fields': ('recovery_token', 'discount_code', 'discount_percentage')}),
        ('Email Tracking', {'fields': ('reminder_1_sent', 'reminder_2_sent', 'reminder_3_sent')}),
        ('Timestamps', {'fields': ('created_at', 'updated_at', 'recovered_at')}),
    )
