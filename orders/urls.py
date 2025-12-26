from django.urls import path
from . import views

app_name = 'orders'

urlpatterns = [
    # Checkout
    path('checkout/', views.checkout, name='checkout'),
    path('checkout/success/<str:order_number>/', views.checkout_success, name='checkout_success'),
    path('checkout/apply-coupon/', views.apply_coupon_checkout, name='apply_coupon_checkout'),
    path('checkout/remove-coupon/', views.remove_coupon_checkout, name='remove_coupon_checkout'),
    path('checkout/update-zone/', views.update_delivery_zone, name='update_delivery_zone'),
    path('get-zones/', views.get_zones, name='get_zones'),
    
    # Order tracking (public)
    path('track/', views.order_tracking, name='tracking'),
    path('track/<str:order_number>/', views.order_tracking_detail, name='tracking_detail'),
    
    # Paystack
    path('paystack/initialize/', views.paystack_initialize, name='paystack_initialize'),
    path('paystack/callback/', views.paystack_callback, name='paystack_callback'),
    path('paystack/webhook/', views.paystack_webhook, name='paystack_webhook'),
]
