from django.urls import path
from . import views
from . import reward_views

app_name = 'dashboard'

urlpatterns = [
    # Dashboard home
    path('', views.dashboard_home, name='home'),
    
    # Analytics API endpoints
    path('api/sales-chart/', views.sales_chart_data, name='sales_chart'),
    path('api/orders-chart/', views.orders_chart_data, name='orders_chart'),
    
    # Product Form API endpoints
    path('api/brands-by-category/', views.brands_by_category, name='brands_by_category'),
    path('api/category-info/', views.category_info, name='category_info'),
    
    # Products
    path('products/', views.product_list, name='product_list'),
    path('products/category/<str:category_type>/', views.product_list_by_category, name='product_list_by_category'),
    path('products/add/', views.product_add, name='product_add'),
    path('products/<int:pk>/edit/', views.product_edit, name='product_edit'),
    path('products/<int:pk>/delete/', views.product_delete, name='product_delete'),
    
    # Categories
    path('categories/', views.category_list, name='category_list'),
    path('categories/add/', views.category_add, name='category_add'),
    path('categories/<int:pk>/edit/', views.category_edit, name='category_edit'),
    path('categories/<int:pk>/delete/', views.category_delete, name='category_delete'),
    
    # Orders
    path('orders/', views.order_list, name='order_list'),
    path('orders/<int:pk>/', views.order_detail, name='order_detail'),
    path('orders/<int:pk>/update-status/', views.order_update_status, name='order_update_status'),
    
    # Users
    path('users/', views.user_list, name='user_list'),
    path('users/<int:pk>/', views.user_detail, name='user_detail'),
    
    # Reviews
    path('reviews/', views.review_list, name='review_list'),
    path('reviews/<int:pk>/', views.review_detail, name='review_detail'),
    path('reviews/<int:pk>/approve/', views.review_approve, name='review_approve'),
    path('reviews/<int:pk>/reject/', views.review_reject, name='review_reject'),
    path('reviews/<int:pk>/delete/', views.review_delete, name='review_delete'),
    path('reviews/<int:pk>/reply/', views.review_reply, name='review_reply'),
    
    # Coupons
    path('coupons/', views.coupon_list, name='coupon_list'),
    path('coupons/add/', views.coupon_add, name='coupon_add'),
    path('coupons/<int:pk>/edit/', views.coupon_edit, name='coupon_edit'),
    path('coupons/<int:pk>/delete/', views.coupon_delete, name='coupon_delete'),
    
    # Banners
    path('banners/', views.banner_list, name='banner_list'),
    path('banners/add/', views.banner_add, name='banner_add'),
    path('banners/<int:pk>/edit/', views.banner_edit, name='banner_edit'),
    path('banners/<int:pk>/delete/', views.banner_delete, name='banner_delete'),
    
    # Brands
    path('brands/', views.brand_list, name='brand_list'),
    path('brands/add/', views.brand_add, name='brand_add'),
    path('brands/<int:pk>/edit/', views.brand_edit, name='brand_edit'),
    path('brands/<int:pk>/delete/', views.brand_delete, name='brand_delete'),
    
    # Promotions
    path('promotions/', views.promotion_list, name='promotion_list'),
    path('promotions/add/', views.promotion_add, name='promotion_add'),
    path('promotions/<int:pk>/edit/', views.promotion_edit, name='promotion_edit'),
    path('promotions/<int:pk>/delete/', views.promotion_delete, name='promotion_delete'),
    
    # Adverts
    path('adverts/', views.advert_list, name='advert_list'),
    path('adverts/add/', views.advert_add, name='advert_add'),
    path('adverts/<int:pk>/edit/', views.advert_edit, name='advert_edit'),
    path('adverts/<int:pk>/delete/', views.advert_delete, name='advert_delete'),
    
    # Settings
    path('settings/', views.site_settings, name='settings'),
    
    # Analytics
    path('analytics/', views.analytics, name='analytics'),
    
    # Integration Testing
    path('test-email/', views.test_email, name='test_email'),
    path('test-paystack/', views.test_paystack, name='test_paystack'),
    path('test-cloudinary/', views.test_cloudinary, name='test_cloudinary'),
    
    # Homepage Sections (Jumia-style)
    path('sections/', views.homepage_section_list, name='homepage_section_list'),
    path('sections/add/', views.homepage_section_add, name='homepage_section_add'),
    path('sections/<int:pk>/edit/', views.homepage_section_edit, name='homepage_section_edit'),
    path('sections/<int:pk>/delete/', views.homepage_section_delete, name='homepage_section_delete'),
    path('sections/reorder/', views.homepage_section_reorder, name='homepage_section_reorder'),
    
    # SEO Content
    path('seo/', views.seo_content_list, name='seo_content_list'),
    path('seo/<str:page>/edit/', views.seo_content_edit, name='seo_content_edit'),
    
    # Delivery Zones
    path('delivery-zones/', views.delivery_zone_list, name='delivery_zone_list'),
    path('delivery-zones/add/', views.delivery_zone_add, name='delivery_zone_add'),
    path('delivery-zones/<int:pk>/edit/', views.delivery_zone_edit, name='delivery_zone_edit'),
    path('delivery-zones/<int:pk>/delete/', views.delivery_zone_delete, name='delivery_zone_delete'),
    
    # Backup & Restore
    path('backups/', views.backup_list, name='backup_list'),
    path('backups/create/', views.backup_create, name='backup_create'),
    path('backups/upload/', views.backup_upload, name='backup_upload'),
    path('backups/<path:filename>/restore/', views.backup_restore, name='backup_restore'),
    path('backups/<path:filename>/delete/', views.backup_delete, name='backup_delete'),
    path('backups/<path:filename>/download/', views.backup_download, name='backup_download'),
    
    # Inventory Management
    path('inventory/out-of-stock/', views.out_of_stock_list, name='out_of_stock_list'),
    path('inventory/restock/<int:pk>/', views.restock_product, name='restock_product'),
    path('inventory/restock-variation/<int:pk>/', views.restock_variation, name='restock_variation'),
    
    # Debug Tools
    path('debug/cloudinary/', views.cloudinary_debug, name='cloudinary_debug'),
    
    # Rewards & Loyalty Management
    path('rewards/', reward_views.reward_dashboard, name='reward_dashboard'),
    path('rewards/settings/', reward_views.reward_settings, name='reward_settings'),
    path('rewards/products/', reward_views.manage_reward_products, name='manage_reward_products'),
    path('rewards/products/add/', reward_views.create_reward_product, name='create_reward_product'),
    path('rewards/products/<int:pk>/edit/', reward_views.edit_reward_product, name='edit_reward_product'),
    path('rewards/products/<int:pk>/delete/', reward_views.delete_reward_product, name='delete_reward_product'),
    path('rewards/user/<int:user_id>/', reward_views.user_loyalty_details, name='user_loyalty_details'),
    path('rewards/user/<int:user_id>/add-points/', reward_views.add_user_points, name='add_user_points'),
    path('rewards/user/<int:user_id>/deduct-points/', reward_views.deduct_user_points, name='deduct_user_points'),
    path('rewards/reports/', reward_views.loyalty_reports, name='loyalty_reports'),
]
