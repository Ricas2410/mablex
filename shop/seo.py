"""
SEO utilities and helpers for Mablex Store.
Provides structured data, meta tags, and SEO optimization.
"""

from django.conf import settings
from django.urls import reverse


def get_product_structured_data(product, request):
    """Generate JSON-LD structured data for product pages."""
    from django.conf import settings
    # Use CANONICAL_DOMAIN to ensure HTTPS
    base_url = getattr(settings, 'CANONICAL_DOMAIN', 'https://mablex.store')
    
    data = {
        "@context": "https://schema.org/",
        "@type": "Product",
        "name": product.name,
        "description": product.description[:200] if product.description else product.name,
        "sku": f"MBX-{product.id}",
        "brand": {
            "@type": "Brand",
            "name": "Mablex Store"
        },
        "offers": {
            "@type": "Offer",
            "url": base_url + product.get_absolute_url(),
            "priceCurrency": "GHS",
            "price": str(product.price),
            "availability": "https://schema.org/InStock" if product.is_in_stock else "https://schema.org/OutOfStock",
            "seller": {
                "@type": "Organization",
                "name": "Mablex Store"
            }
        }
    }
    
    # Add image if available
    if product.image:
        data["image"] = base_url + product.image.url
    
    # Add rating if available
    if hasattr(product, 'average_rating') and product.average_rating:
        data["aggregateRating"] = {
            "@type": "AggregateRating",
            "ratingValue": str(product.average_rating),
            "reviewCount": str(product.reviews_count) if hasattr(product, 'reviews_count') else "1"
        }
    
    return data


def get_breadcrumb_structured_data(breadcrumbs, request):
    """Generate JSON-LD breadcrumb structured data."""
    from django.conf import settings
    # Use CANONICAL_DOMAIN to ensure HTTPS
    base_url = getattr(settings, 'CANONICAL_DOMAIN', 'https://mablex.store')
    
    items = []
    for position, (name, url) in enumerate(breadcrumbs, start=1):
        items.append({
            "@type": "ListItem",
            "position": position,
            "name": name,
            "item": base_url + url if url else base_url
        })
    
    return {
        "@context": "https://schema.org/",
        "@type": "BreadcrumbList",
        "itemListElement": items
    }


def get_organization_structured_data(request):
    """Generate JSON-LD organization structured data."""
    from django.conf import settings
    # Use CANONICAL_DOMAIN to ensure HTTPS
    base_url = getattr(settings, 'CANONICAL_DOMAIN', 'https://mablex.store')
    
    return {
        "@context": "https://schema.org/",
        "@type": "Organization",
        "name": "Mablex Store",
        "url": base_url,
        "logo": base_url + "/static/images/logo.png",
        "description": "Ghana's trusted online store for premium perfumes, beauty products, fashion, electronics, and more. Quality products at affordable prices with fast delivery.",
        "address": {
            "@type": "PostalAddress",
            "addressCountry": "GH",
            "addressLocality": "Accra"
        },
        "contactPoint": {
            "@type": "ContactPoint",
            "telephone": "+233-XX-XXX-XXXX",
            "contactType": "Customer Service",
            "email": "support@mablex.store",
            "availableLanguage": ["English"]
        },
        "sameAs": [
            "https://www.facebook.com/mablexstore",
            "https://www.instagram.com/mablexstore",
            "https://twitter.com/mablexstore"
        ]
    }


def get_website_structured_data(request):
    """Generate JSON-LD website structured data."""
    from django.conf import settings
    # Use CANONICAL_DOMAIN to ensure HTTPS
    base_url = getattr(settings, 'CANONICAL_DOMAIN', 'https://mablex.store')
    
    return {
        "@context": "https://schema.org/",
        "@type": "WebSite",
        "name": "Mablex Store",
        "url": base_url,
        "potentialAction": {
            "@type": "SearchAction",
            "target": {
                "@type": "EntryPoint",
                "urlTemplate": base_url + "/shop/?q={search_term_string}"
            },
            "query-input": "required name=search_term_string"
        }
    }


def generate_meta_tags(title, description, keywords=None, image=None, url=None, request=None):
    """Generate comprehensive meta tags for a page."""
    from django.conf import settings
    # Use CANONICAL_DOMAIN to ensure HTTPS
    base_url = getattr(settings, 'CANONICAL_DOMAIN', 'https://mablex.store') if request else settings.SITE_URL
    
    meta_tags = {
        'title': title,
        'description': description,
        'keywords': keywords or 'online shopping ghana, mablex store, quality products',
        'og_title': title,
        'og_description': description,
        'og_image': image or f'{base_url}/static/images/og-image.png',
        'og_url': url or base_url,
        'twitter_card': 'summary_large_image',
        'twitter_title': title,
        'twitter_description': description,
        'twitter_image': image or f'{base_url}/static/images/og-image.png',
    }
    
    return meta_tags


def get_sitemap_urls():
    """Generate list of URLs for sitemap."""
    from shop.models import Product, Category
    
    urls = [
        {'loc': '/', 'priority': 1.0, 'changefreq': 'daily'},
        {'loc': '/shop/', 'priority': 0.9, 'changefreq': 'daily'},
        {'loc': '/deals/', 'priority': 0.9, 'changefreq': 'daily'},
        {'loc': '/about/', 'priority': 0.5, 'changefreq': 'monthly'},
        {'loc': '/contact/', 'priority': 0.5, 'changefreq': 'monthly'},
        {'loc': '/faqs/', 'priority': 0.5, 'changefreq': 'monthly'},
    ]
    
    # Add categories
    for category in Category.objects.filter(is_active=True):
        urls.append({
            'loc': category.get_absolute_url(),
            'priority': 0.8,
            'changefreq': 'weekly'
        })
    
    # Add products
    for product in Product.objects.filter(is_active=True):
        urls.append({
            'loc': product.get_absolute_url(),
            'priority': 0.7,
            'changefreq': 'weekly'
        })
    
    return urls
