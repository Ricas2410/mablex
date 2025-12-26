from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.template.loader import render_to_string

from .models import Cart, CartItem
from shop.models import Product, ProductVariation, Coupon


def get_or_create_cart(request):
    """Get or create cart for the current user/session."""
    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
        # Merge session cart if exists
        session_key = request.session.session_key
        if session_key:
            try:
                session_cart = Cart.objects.get(session_key=session_key, user__isnull=True)
                # Move items from session cart to user cart
                for item in session_cart.items.all():
                    existing_item = cart.items.filter(
                        product=item.product, 
                        variation=item.variation
                    ).first()
                    if existing_item:
                        existing_item.quantity += item.quantity
                        existing_item.save()
                    else:
                        item.cart = cart
                        item.save()
                session_cart.delete()
            except Cart.DoesNotExist:
                pass
    else:
        if not request.session.session_key:
            request.session.create()
        session_key = request.session.session_key
        cart, _ = Cart.objects.get_or_create(session_key=session_key, user__isnull=True)
    return cart


def cart_view(request):
    """Display cart page."""
    cart = get_or_create_cart(request)
    
    # Prefetch related variations to avoid N+1 queries
    cart.items.prefetch_related('variation', 'product').all()
    
    # Get coupon from session
    coupon_code = request.session.get('coupon_code')
    coupon = None
    discount = 0
    
    if coupon_code:
        try:
            coupon = Coupon.objects.get(code=coupon_code)
            if coupon.is_valid:
                discount = coupon.calculate_discount(cart.subtotal)
            else:
                del request.session['coupon_code']
                coupon = None
        except Coupon.DoesNotExist:
            del request.session['coupon_code']
    
    # Get recently viewed products from session
    recently_viewed_ids = request.session.get('recently_viewed', [])
    recently_viewed = Product.objects.filter(id__in=recently_viewed_ids, is_active=True)[:6] if recently_viewed_ids else []
    
    # Get top selling products (using views_count as proxy for popularity)
    top_selling = Product.objects.filter(is_active=True).order_by('-views_count', '-created_at')[:6]
    
    # Get recommended products based on cart items
    cart_product_ids = cart.items.values_list('product_id', flat=True)
    cart_categories = Product.objects.filter(id__in=cart_product_ids).values_list('category_id', flat=True)
    recommended_products = Product.objects.filter(
        category_id__in=cart_categories,
        is_active=True
    ).exclude(id__in=cart_product_ids).order_by('-views_count', '-created_at')[:5]
    
    context = {
        'cart': cart,
        'coupon': coupon,
        'discount': discount,
        'total': cart.get_total(discount),
        'recently_viewed': recently_viewed,
        'top_selling': top_selling,
        'recommended_products': recommended_products,
    }
    return render(request, 'cart/cart.html', context)


@require_POST
def cart_add(request, product_id):
    """Add product to cart."""
    cart = get_or_create_cart(request)
    product = get_object_or_404(Product, id=product_id, is_active=True)
    
    quantity_str = request.POST.get('quantity', '1')
    quantity = int(quantity_str) if quantity_str else 1
    variation_id = request.POST.get('variation_id') or None
    
    variation = None
    if variation_id:
        variation = get_object_or_404(ProductVariation, id=variation_id, product=product, is_active=True)
    
    # Check stock
    available_stock = variation.stock if variation else product.stock
    if product.track_inventory and quantity > available_stock:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': False, 
                'message': f'Only {available_stock} items available in stock'
            })
        messages.error(request, f'Only {available_stock} items available in stock')
        return redirect('shop:product_detail', slug=product.slug)
    
    # Add or update cart item
    cart_item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        variation=variation,
        defaults={'quantity': quantity}
    )
    
    if not created:
        cart_item.quantity += quantity
        cart_item.save()
    
    message = f'{product.name} added to cart'
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'success': True,
            'message': message,
            'cart_count': cart.items_count,
            'cart_subtotal': str(cart.subtotal),
        })
    
    messages.success(request, message)
    return redirect('cart:cart')


@require_POST
def cart_update(request, item_id):
    """Update cart item quantity."""
    cart = get_or_create_cart(request)
    cart_item = get_object_or_404(CartItem, id=item_id, cart=cart)
    
    quantity = int(request.POST.get('quantity', 1))
    
    if quantity <= 0:
        cart_item.delete()
        message = 'Item removed from cart'
    else:
        # Check stock
        available_stock = cart_item.get_stock()
        if cart_item.product.track_inventory and quantity > available_stock:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': f'Only {available_stock} items available'
                })
            messages.error(request, f'Only {available_stock} items available')
            return redirect('cart:cart')
        
        cart_item.quantity = quantity
        cart_item.save()
        message = 'Cart updated'
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        # Get updated coupon discount
        coupon_code = request.session.get('coupon_code')
        discount = 0
        if coupon_code:
            try:
                coupon = Coupon.objects.get(code=coupon_code)
                if coupon.is_valid:
                    discount = coupon.calculate_discount(cart.subtotal)
            except Coupon.DoesNotExist:
                pass
        
        return JsonResponse({
            'success': True,
            'message': message,
            'cart_count': cart.items_count,
            'cart_subtotal': str(cart.subtotal),
            'cart_total': str(cart.get_total(discount)),
            'item_total': str(cart_item.total_price) if quantity > 0 else '0',
        })
    
    messages.success(request, message)
    return redirect('cart:cart')


@require_POST
def cart_remove(request, item_id):
    """Remove item from cart."""
    import sys
    print(f'\n=== SERVER DEBUG: cart_remove called ===', file=sys.stderr)
    print(f'Item ID: {item_id}', file=sys.stderr)
    print(f'Request method: {request.method}', file=sys.stderr)
    print(f'X-Requested-With: {request.headers.get("X-Requested-With")}', file=sys.stderr)
    
    cart = get_or_create_cart(request)
    print(f'Cart ID: {cart.id}', file=sys.stderr)
    
    cart_item = get_object_or_404(CartItem, id=item_id, cart=cart)
    product_name = cart_item.product.name
    print(f'Product: {product_name}', file=sys.stderr)
    
    cart_item.delete()
    print(f'✓ Item deleted from database', file=sys.stderr)
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        print(f'✓ AJAX request detected', file=sys.stderr)
        # Get updated coupon discount
        coupon_code = request.session.get('coupon_code')
        discount = 0
        if coupon_code:
            try:
                coupon = Coupon.objects.get(code=coupon_code)
                if coupon.is_valid:
                    discount = coupon.calculate_discount(cart.subtotal)
            except Coupon.DoesNotExist:
                pass
        
        response_data = {
            'success': True,
            'message': f'{product_name} removed from cart',
            'cart_count': cart.items_count,
            'cart_subtotal': str(cart.subtotal),
            'cart_total': str(cart.get_total(discount)),
        }
        print(f'Response: {response_data}', file=sys.stderr)
        return JsonResponse(response_data)
    
    messages.success(request, f'{product_name} removed from cart')
    return redirect('cart:cart')


@require_POST
def cart_clear(request):
    """Clear all items from cart."""
    cart = get_or_create_cart(request)
    cart.clear()
    
    # Clear coupon
    if 'coupon_code' in request.session:
        del request.session['coupon_code']
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'success': True,
            'message': 'Cart cleared',
            'cart_count': 0,
        })
    
    messages.success(request, 'Cart cleared')
    return redirect('cart:cart')


@require_POST
def apply_coupon(request):
    """Apply coupon code to cart."""
    cart = get_or_create_cart(request)
    code = request.POST.get('coupon_code', '').strip().upper()
    
    if not code:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'message': 'Please enter a coupon code'})
        messages.error(request, 'Please enter a coupon code')
        return redirect('cart:cart')
    
    try:
        coupon = Coupon.objects.get(code=code)
        
        if not coupon.is_valid:
            message = 'This coupon is no longer valid'
        elif cart.subtotal < coupon.minimum_order_amount:
            message = f'Minimum order amount for this coupon is GH₵{coupon.minimum_order_amount}'
        else:
            request.session['coupon_code'] = code
            discount = coupon.calculate_discount(cart.subtotal)
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'message': 'Coupon applied successfully!',
                    'discount': str(discount),
                    'cart_total': str(cart.get_total(discount)),
                })
            messages.success(request, 'Coupon applied successfully!')
            return redirect('cart:cart')
    except Coupon.DoesNotExist:
        message = 'Invalid coupon code'
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': False, 'message': message})
    messages.error(request, message)
    return redirect('cart:cart')


@require_POST
def remove_coupon(request):
    """Remove applied coupon."""
    if 'coupon_code' in request.session:
        del request.session['coupon_code']
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        cart = get_or_create_cart(request)
        return JsonResponse({
            'success': True,
            'message': 'Coupon removed',
            'cart_total': str(cart.subtotal),
        })
    
    messages.success(request, 'Coupon removed')
    return redirect('cart:cart')


def mini_cart(request):
    """Return mini cart HTML for AJAX updates."""
    cart = get_or_create_cart(request)
    html = render_to_string('cart/includes/mini_cart.html', {'cart': cart}, request=request)
    return JsonResponse({
        'html': html,
        'cart_count': cart.items_count,
    })


def cart_count(request):
    """Return current cart count as JSON (for AJAX updates)."""
    cart = get_or_create_cart(request)
    return JsonResponse({
        'count': cart.items_count,
        'success': True
    })


def buy_now(request, product_id):
    """
    Buy Now - Add product to cart and redirect directly to checkout.
    Clears existing cart and adds only the selected product.
    """
    product = get_object_or_404(Product, id=product_id, is_active=True)
    
    # Handle empty quantity string to avoid ValueError
    quantity_str = request.POST.get('quantity', '1')
    quantity = int(quantity_str) if quantity_str else 1
    variation_id = request.POST.get('variation_id') or None
    
    # Check stock
    variation = None
    if variation_id:
        variation = get_object_or_404(ProductVariation, id=variation_id, product=product)
        available_stock = variation.stock
    else:
        available_stock = product.stock
    
    if product.track_inventory and quantity > available_stock:
        messages.error(request, f'Only {available_stock} items available')
        return redirect('shop:product_detail', slug=product.slug)
    
    # Get or create cart
    cart = get_or_create_cart(request)
    
    # Clear existing items for Buy Now (single product checkout)
    cart.items.all().delete()
    
    # Add the product
    CartItem.objects.create(
        cart=cart,
        product=product,
        variation=variation,
        quantity=quantity
    )
    
    # Store flag to indicate this is a Buy Now checkout
    request.session['buy_now'] = True
    
    # Redirect to checkout
    return redirect('orders:checkout')
