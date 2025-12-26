from .models import Category


def categories_context(request):
    """Make categories available in all templates for navigation."""
    # Get only parent categories (top-level) with their children
    nav_categories = Category.objects.filter(
        is_active=True, 
        parent__isnull=True  # Only parent categories
    ).prefetch_related('children').order_by('order', 'name')
    
    return {
        'nav_categories': nav_categories,
    }


def wishlist_context(request):
    """Add wishlist count to all templates."""
    wishlist_count = 0
    if request.user.is_authenticated:
        from accounts.models import Wishlist
        wishlist_count = Wishlist.objects.filter(user=request.user).count()
    
    return {
        'wishlist_count': wishlist_count,
    }
