from django.conf import settings
from django.contrib.sites.models import Site

def seo_context(request):
    """Add SEO-related context to all templates."""
    
    # Get the current site
    site = Site.objects.get_current()
    
    # Build the canonical URL - always use HTTPS in production
    # Fly.io handles HTTPS termination, so we always use HTTPS for canonical URLs
    from django.conf import settings
    if hasattr(settings, 'IS_PRODUCTION') and settings.IS_PRODUCTION:
        scheme = 'https'
    else:
        scheme = 'https' if request.is_secure() else 'http'
    
    # Always use non-www version as canonical
    host = request.get_host().replace('www.', '')
    canonical_url = f"{scheme}://{host}{request.get_full_path()}"
    
    # Default SEO metadata
    seo = {
        'canonical_url': canonical_url,
        'site_name': site.name,
        'site_domain': site.domain,
        'og_type': 'website',
        'twitter_card': 'summary_large_image',
        'twitter_site': '@mablexstore',  # Update with actual Twitter handle
    }
    
    # Add page-specific metadata based on path
    path = request.path.strip('/')
    
    if path == '' or path == 'home':
        seo.update({
            'title': 'Mablex Store - Quality Products. Shop Smart. Ghana.',
            'description': 'Your one-stop destination for premium perfumes, beauty essentials, fashion, and lifestyle products in Ghana. Shop quality products at affordable prices.',
            'keywords': 'online shopping Ghana, Mablex store, quality products, perfumes Ghana, fashion Ghana, electronics Ghana',
            'og_image': f"{scheme}://{host}/static/images/og-home.jpg",
        })
    elif path.startswith('shop/'):
        if 'category' in path:
            # Category page
            seo.update({
                'title': 'Shop by Category - Mablex Store Ghana',
                'description': 'Browse our wide range of products by category. Find electronics, fashion, beauty products, and more at Mablex Store.',
                'keywords': 'shop by category Ghana, online categories, electronics Ghana, fashion Ghana',
            })
        else:
            # General shop page
            seo.update({
                'title': 'Shop All Products - Mablex Store Ghana',
                'description': 'Discover our complete collection of quality products. From electronics to fashion, we have everything you need.',
                'keywords': 'shop online Ghana, buy products Ghana, online store Ghana, quality goods',
            })
    elif path.startswith('product/'):
        # Product detail page - handled in view
        pass
    elif path.startswith('cart'):
        seo.update({
            'title': 'Shopping Cart - Mablex Store',
            'description': 'Review your shopping cart and proceed to checkout at Mablex Store Ghana.',
            'noindex': True,  # Don't index cart pages
        })
    elif path.startswith('checkout'):
        seo.update({
            'title': 'Checkout - Mablex Store',
            'description': 'Complete your purchase securely at Mablex Store Ghana.',
            'noindex': True,  # Don't index checkout pages
        })
    elif path.startswith('accounts'):
        if 'login' in path:
            seo.update({
                'title': 'Login - Mablex Store',
                'noindex': True,
            })
        elif 'register' in path:
            seo.update({
                'title': 'Register - Mablex Store',
                'noindex': True,
            })
        else:
            seo.update({
                'title': 'My Account - Mablex Store',
                'noindex': True,
            })
    elif path == 'about':
        seo.update({
            'title': 'About Us - Mablex Store Ghana',
            'description': 'Learn about Mablex Store - your trusted online shopping destination in Ghana. Quality products, excellent service.',
            'keywords': 'about Mablex store, online shopping Ghana, company profile',
        })
    elif path == 'contact':
        seo.update({
            'title': 'Contact Us - Mablex Store Ghana',
            'description': 'Get in touch with Mablex Store. Find our contact information, location, and reach out for any inquiries.',
            'keywords': 'contact Mablex store, customer service Ghana, support',
        })
    
    return {
        'seo': seo
    }
