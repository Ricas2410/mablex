"""
URL configuration for Mablex Store.
"""
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import TemplateView
from shop.sitemaps import StaticViewSitemap, ProductSitemap, CategorySitemap
from shop import views as shop_views

urlpatterns = [
    # SEO Files
    path('robots.txt', TemplateView.as_view(template_name='robots.txt', content_type='text/plain'), name='robots'),
    path('llms.txt', TemplateView.as_view(template_name='llms.txt', content_type='text/plain'), name='llms'),
    
    # Dynamic Sitemap
    path('sitemap.xml', shop_views.dynamic_sitemap, name='sitemap'),
    # Django sitemap (disabled - using custom implementation)
    # path('sitemap-django.xml', sitemap, {
    #     'sitemaps': {
    #         'static': StaticViewSitemap,
    #         'products': ProductSitemap,
    #         'categories': CategorySitemap,
    #     }
    # }, name='django.contrib.sitemaps.views.sitemap'),
    
    # Django Admin (master admin dashboard)
    path('admin/', admin.site.urls),
    
    # Authentication (django-allauth)
    path('accounts/', include('allauth.urls')),
    
    # Custom account pages
    path('account/', include('accounts.urls', namespace='accounts')),
    
    # Shop pages
    path('', include('shop.urls', namespace='shop')),
    
    # Cart
    path('cart/', include('cart.urls', namespace='cart')),
    
    # Orders & Checkout
    path('orders/', include('orders.urls', namespace='orders')),
    
    # Custom Admin Dashboard
    path('admin-dashboard/', include('dashboard.urls', namespace='dashboard')),
    
    # Product Monitor
    path('admin-dashboard/monitor/', include('product_monitor.urls', namespace='product_monitor')),
]

# Custom error handlers
handler404 = 'mablex.custom_handlers.custom_404_view'
handler500 = 'mablex.custom_handlers.custom_500_view'

# Browser reload for development
if settings.DEBUG:
    urlpatterns += [
        path("__reload__/", include("django_browser_reload.urls")),
    ]
    # Serve media files in development
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
