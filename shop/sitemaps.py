from django.contrib.sitemaps import Sitemap
from django.urls import reverse
from .models import Product, Category, Brand


class StaticViewSitemap(Sitemap):
    """Sitemap for static pages with custom priorities."""
    protocol = 'https'

    def items(self):
        # Return tuples of (url_name, priority, changefreq)
        return [
            ('shop:home', 1.0, 'daily'),
            ('shop:shop', 0.9, 'daily'),
            ('shop:deals', 0.9, 'daily'),
            ('shop:promotions', 0.8, 'daily'),
            ('shop:flash_sale', 0.8, 'hourly'),
            ('shop:about', 0.6, 'monthly'),
            ('shop:contact', 0.6, 'monthly'),
            ('shop:faqs', 0.5, 'monthly'),
            ('shop:terms', 0.4, 'yearly'),
            ('shop:privacy', 0.4, 'yearly'),
            ('shop:shipping', 0.5, 'monthly'),
            ('shop:returns', 0.5, 'monthly'),
        ]

    def location(self, item):
        return reverse(item[0])

    def priority(self, item):
        return item[1]

    def changefreq(self, item):
        return item[2]


class ProductSitemap(Sitemap):
    """Sitemap for product pages."""
    changefreq = 'daily'
    priority = 0.8
    protocol = 'https'

    def items(self):
        return Product.objects.filter(is_active=True)

    def lastmod(self, obj):
        return obj.updated_at

    def location(self, obj):
        return reverse('shop:product_detail', kwargs={'slug': obj.slug})


class CategorySitemap(Sitemap):
    """Sitemap for category pages."""
    changefreq = 'weekly'
    priority = 0.7
    protocol = 'https'

    def items(self):
        return Category.objects.filter(is_active=True)

    def lastmod(self, obj):
        return obj.updated_at

    def location(self, obj):
        return reverse('shop:category', kwargs={'slug': obj.slug})



