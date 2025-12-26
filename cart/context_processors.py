from .models import Cart


def cart_context(request):
    """Make cart available in all templates."""
    cart = None
    cart_items_count = 0
    
    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
    else:
        session_key = request.session.session_key
        if session_key:
            cart = Cart.objects.filter(session_key=session_key).first()
    
    if cart:
        cart_items_count = cart.items_count
    
    return {
        'cart': cart,
        'cart_items_count': cart_items_count,
    }
