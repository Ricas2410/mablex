from django import template
from django.utils.safestring import mark_safe
from shop.models import Category, Product

register = template.Library()


@register.simple_tag
def get_categories():
    """Get all active parent categories for navigation."""
    return Category.objects.filter(is_active=True, parent__isnull=True).order_by('order', 'name')


@register.simple_tag
def get_featured_products(limit=8):
    """Get featured products."""
    return Product.objects.filter(is_active=True, is_featured=True)[:limit]


@register.simple_tag
def get_trending_products(limit=8):
    """Get trending products."""
    return Product.objects.filter(is_active=True, is_trending=True)[:limit]


@register.simple_tag
def get_new_arrivals(limit=8):
    """Get newest products."""
    return Product.objects.filter(is_active=True).order_by('-created_at')[:limit]


@register.filter
def currency(value):
    """Format value as Ghana Cedis."""
    try:
        return f"GH₵{float(value):,.2f}"
    except (ValueError, TypeError):
        return value


@register.filter
def stars(rating):
    """Generate star rating HTML."""
    try:
        rating = int(float(rating))
    except (ValueError, TypeError):
        rating = 0
    
    filled = '★' * rating
    empty = '☆' * (5 - rating)
    return mark_safe(f'<span class="text-brand-amber">{filled}</span><span class="text-gray-300">{empty}</span>')


@register.filter
def discount_percent(product):
    """Calculate discount percentage."""
    if product.compare_at_price and product.compare_at_price > product.price:
        discount = ((product.compare_at_price - product.price) / product.compare_at_price) * 100
        return int(discount)
    return 0


@register.inclusion_tag('shop/includes/product_card.html')
def product_card(product):
    """Render a product card."""
    return {'product': product}


@register.filter
def get_item(dictionary, key):
    """Get value from dictionary by key."""
    if dictionary is None:
        return None
    return dictionary.get(key)


@register.simple_tag(takes_context=True)
def query_transform(context, **kwargs):
    """Add or update query parameters while preserving existing ones."""
    query = context['request'].GET.copy()
    for key, value in kwargs.items():
        if value:
            query[key] = value
        elif key in query:
            del query[key]
    return query.urlencode()
