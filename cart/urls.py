from django.urls import path
from . import views

app_name = 'cart'

urlpatterns = [
    # Cart page
    path('', views.cart_view, name='cart'),
    
    # Cart actions
    path('add/<int:product_id>/', views.cart_add, name='add'),
    path('buy-now/<int:product_id>/', views.buy_now, name='buy_now'),
    path('update/<int:item_id>/', views.cart_update, name='update'),
    path('remove/<int:item_id>/', views.cart_remove, name='remove'),
    path('clear/', views.cart_clear, name='clear'),
    
    # Coupon
    path('apply-coupon/', views.apply_coupon, name='apply_coupon'),
    path('remove-coupon/', views.remove_coupon, name='remove_coupon'),
    
    # Mini cart (AJAX)
    path('mini/', views.mini_cart, name='mini_cart'),
    path('count/', views.cart_count, name='cart_count'),
]
