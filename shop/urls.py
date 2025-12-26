from django.urls import path
from . import views

app_name = 'shop'

urlpatterns = [
    # Homepage
    path('', views.home, name='home'),
    
    # Shop / Browse
    path('shop/', views.shop, name='shop'),
    path('shop/category/<slug:slug>/', views.category_products, name='category'),
    
    # Product detail
    path('product/<slug:slug>/', views.product_detail, name='product_detail'),
    
    # Search
    path('search/', views.search, name='search'),
    path('api/search/autocomplete/', views.search_autocomplete, name='search_autocomplete'),
    
    # Sitemap
    path('sitemap.xml', views.dynamic_sitemap, name='sitemap'),
    
    # Newsletter
    path('newsletter/subscribe/', views.newsletter_subscribe, name='newsletter_subscribe'),
    
    # Static pages
    path('about/', views.about, name='about'),
    path('contact/', views.contact, name='contact'),
    path('terms/', views.terms, name='terms'),
    path('privacy/', views.privacy, name='privacy'),
    path('faqs/', views.faqs, name='faqs'),
    path('shipping/', views.shipping, name='shipping'),
    path('returns/', views.returns, name='returns'),
    
    # PWA
    path('manifest.json', views.pwa_manifest, name='pwa_manifest'),
    path('sw.js', views.pwa_service_worker, name='pwa_service_worker'),
    path('offline/', views.offline_page, name='offline'),
    
    # API
    path('api/product/<slug:slug>/', views.product_api, name='product_api'),
    path('api/product/<int:product_id>/variations/', views.product_variations_api, name='product_variations_api'),
    path('api/recently-viewed/', views.recently_viewed_products, name='recently_viewed_api'),
    
    # Stock Notifications
    path('notify-stock/<int:product_id>/', views.notify_stock, name='notify_stock'),
    
    # Reviews
    path('review/<int:product_id>/', views.submit_review, name='submit_review'),
    path('review/<int:review_id>/edit/', views.edit_review, name='edit_review'),
    path('review/<int:review_id>/delete/', views.delete_review, name='delete_review'),
    
    # Product Comparison
    path('compare/', views.compare_products, name='compare'),
    path('compare/add/<int:product_id>/', views.add_to_compare, name='add_to_compare'),
    path('compare/remove/<int:product_id>/', views.remove_from_compare, name='remove_from_compare'),
    
    # Promotions & Sales
    path('promotions/', views.promotions, name='promotions'),
    path('promotions/<slug:slug>/', views.promotion_detail, name='promotion_detail'),
    path('flash-sale/', views.flash_sale, name='flash_sale'),
    path('deals/', views.deals, name='deals'),
    
    # Load More & API Endpoints
    path('api/load-more/', views.load_more_products, name='load_more_products'),
    path('api/delivery-info/', views.get_delivery_info, name='delivery_info'),
    path('api/section/<slug:section_slug>/products/', views.homepage_section_products, name='section_products'),
]
