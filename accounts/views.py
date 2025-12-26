from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST

from django.db.models import Count, Avg, Q, F, ExpressionWrapper, FloatField

from .models import User, Address, Wishlist
from orders.models import Order, OrderItem
from shop.models import Product


@login_required
def account_dashboard(request):
    """User account dashboard."""
    recent_orders = Order.objects.filter(user=request.user).order_by('-created_at')[:5]
    wishlist_count = Wishlist.objects.filter(user=request.user).count()
    addresses_count = Address.objects.filter(user=request.user).count()
    
    context = {
        'recent_orders': recent_orders,
        'wishlist_count': wishlist_count,
        'addresses_count': addresses_count,
        'total_orders': Order.objects.filter(user=request.user).count(),
    }
    return render(request, 'accounts/dashboard.html', context)


@login_required
def profile(request):
    """User profile page."""
    return render(request, 'accounts/profile.html')


@login_required
def profile_edit(request):
    """Edit user profile."""
    if request.method == 'POST':
        user = request.user
        user.first_name = request.POST.get('first_name', user.first_name)
        user.last_name = request.POST.get('last_name', user.last_name)
        user.phone = request.POST.get('phone', user.phone)
        user.save()
        
        messages.success(request, 'Profile updated successfully')
        return redirect('accounts:profile')
    
    return render(request, 'accounts/profile_edit.html')


@login_required
def address_list(request):
    """List user addresses."""
    addresses = Address.objects.filter(user=request.user)
    return render(request, 'accounts/address_list.html', {'addresses': addresses})


@login_required
def address_add(request):
    """Add new address."""
    if request.method == 'POST':
        Address.objects.create(
            user=request.user,
            address_type=request.POST.get('address_type', 'shipping'),
            full_name=request.POST.get('full_name'),
            phone=request.POST.get('phone'),
            address_line_1=request.POST.get('address_line_1'),
            address_line_2=request.POST.get('address_line_2', ''),
            city=request.POST.get('city'),
            region=request.POST.get('region'),
            postal_code=request.POST.get('postal_code', ''),
            is_default=request.POST.get('is_default') == 'on',
        )
        messages.success(request, 'Address added successfully')
        return redirect('accounts:address_list')
    
    return render(request, 'accounts/address_form.html', {'action': 'Add'})


@login_required
def address_edit(request, pk):
    """Edit address."""
    address = get_object_or_404(Address, pk=pk, user=request.user)
    
    if request.method == 'POST':
        address.address_type = request.POST.get('address_type', address.address_type)
        address.full_name = request.POST.get('full_name', address.full_name)
        address.phone = request.POST.get('phone', address.phone)
        address.address_line_1 = request.POST.get('address_line_1', address.address_line_1)
        address.address_line_2 = request.POST.get('address_line_2', '')
        address.city = request.POST.get('city', address.city)
        address.region = request.POST.get('region', address.region)
        address.postal_code = request.POST.get('postal_code', '')
        address.is_default = request.POST.get('is_default') == 'on'
        address.save()
        
        messages.success(request, 'Address updated successfully')
        return redirect('accounts:address_list')
    
    return render(request, 'accounts/address_form.html', {'address': address, 'action': 'Edit'})


@login_required
@require_POST
def address_delete(request, pk):
    """Delete address."""
    address = get_object_or_404(Address, pk=pk, user=request.user)
    address.delete()
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'message': 'Address deleted'})
    
    messages.success(request, 'Address deleted successfully')
    return redirect('accounts:address_list')


@login_required
@require_POST
def address_set_default(request, pk):
    """Set address as default."""
    address = get_object_or_404(Address, pk=pk, user=request.user)
    address.is_default = True
    address.save()  # save() method handles unsetting other defaults
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'message': 'Default address updated'})
    
    messages.success(request, 'Default address updated')
    return redirect('accounts:address_list')


@login_required
def order_list(request):
    """List user orders."""
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'accounts/order_list.html', {'orders': orders})


@login_required
def order_detail(request, order_number):
    """Order detail page."""
    order = get_object_or_404(Order, order_number=order_number, user=request.user)
    return render(request, 'accounts/order_detail.html', {'order': order})


@login_required
def wishlist(request):
    """User wishlist."""
    wishlist_items = Wishlist.objects.filter(user=request.user).select_related('product')
    
    # Get recommended products
    recommended_products = get_recommended_products(request.user, limit=8)
    
    context = {
        'wishlist_items': wishlist_items,
        'recommended_products': recommended_products,
    }
    return render(request, 'accounts/wishlist.html', context)


def get_recommended_products(user, limit=8):
    """
    Get recommended products based on:
    - ~30% discount (25-40% range)
    - High rating (4+ stars)
    - Frequently viewed or bought
    """
    # Get product IDs already in user's wishlist to exclude
    wishlist_product_ids = Wishlist.objects.filter(user=user).values_list('product_id', flat=True)
    
    # Get frequently bought products (from completed orders)
    frequently_bought_ids = OrderItem.objects.filter(
        order__status='delivered'
    ).values('product_id').annotate(
        purchase_count=Count('id')
    ).order_by('-purchase_count').values_list('product_id', flat=True)[:50]
    
    # Base queryset: active, in-stock products not in wishlist
    base_qs = Product.objects.filter(
        is_active=True,
        stock__gt=0
    ).exclude(
        id__in=wishlist_product_ids
    ).select_related('category', 'brand')
    
    # Products with ~30% discount (25-40% range)
    # Calculate discount percentage: ((compare_at_price - price) / compare_at_price) * 100
    discounted_products = base_qs.filter(
        compare_at_price__isnull=False,
        compare_at_price__gt=F('price')
    ).annotate(
        calc_discount=ExpressionWrapper(
            (F('compare_at_price') - F('price')) * 100.0 / F('compare_at_price'),
            output_field=FloatField()
        )
    ).filter(
        calc_discount__gte=20,
        calc_discount__lte=45
    )
    
    # Highly rated products (get IDs of products with good reviews)
    highly_rated_ids = Product.objects.filter(
        reviews__is_approved=True
    ).annotate(
        avg_rating=Avg('reviews__rating')
    ).filter(
        avg_rating__gte=4.0
    ).values_list('id', flat=True)
    
    # Combine criteria with scoring
    # Priority: discounted + highly rated + frequently bought/viewed
    recommended = []
    seen_ids = set()
    
    # First: Discounted products that are also highly rated or frequently bought
    priority_products = discounted_products.filter(
        Q(id__in=highly_rated_ids) | Q(id__in=frequently_bought_ids) | Q(views_count__gte=10)
    ).order_by('-views_count')[:limit]
    
    for product in priority_products:
        if product.id not in seen_ids:
            recommended.append(product)
            seen_ids.add(product.id)
    
    # Second: Fill with other discounted products
    if len(recommended) < limit:
        remaining = limit - len(recommended)
        more_discounted = discounted_products.exclude(
            id__in=seen_ids
        ).order_by('-views_count')[:remaining]
        for product in more_discounted:
            if product.id not in seen_ids:
                recommended.append(product)
                seen_ids.add(product.id)
    
    # Third: Fill with frequently bought/viewed products
    if len(recommended) < limit:
        remaining = limit - len(recommended)
        popular_products = base_qs.filter(
            Q(id__in=frequently_bought_ids) | Q(views_count__gte=5)
        ).exclude(
            id__in=seen_ids
        ).order_by('-views_count')[:remaining]
        for product in popular_products:
            if product.id not in seen_ids:
                recommended.append(product)
                seen_ids.add(product.id)
    
    # Fourth: Fill with any other active products
    if len(recommended) < limit:
        remaining = limit - len(recommended)
        other_products = base_qs.exclude(
            id__in=seen_ids
        ).order_by('-views_count', '-created_at')[:remaining]
        for product in other_products:
            if product.id not in seen_ids:
                recommended.append(product)
                seen_ids.add(product.id)
    
    return recommended


@login_required
@require_POST
def wishlist_add(request, product_id):
    """Add product to wishlist."""
    product = get_object_or_404(Product, id=product_id, is_active=True)
    
    wishlist_item, created = Wishlist.objects.get_or_create(
        user=request.user,
        product=product
    )
    
    if created:
        message = f'{product.name} added to wishlist'
    else:
        message = f'{product.name} is already in your wishlist'
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'message': message, 'created': created})
    
    messages.success(request, message)
    return redirect(request.META.get('HTTP_REFERER', 'shop:home'))


@login_required
@require_POST
def wishlist_remove(request, product_id):
    """Remove product from wishlist."""
    product = get_object_or_404(Product, id=product_id)
    
    deleted, _ = Wishlist.objects.filter(user=request.user, product=product).delete()
    
    message = f'{product.name} removed from wishlist' if deleted else 'Product not in wishlist'
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'message': message})
    
    messages.success(request, message)
    return redirect(request.META.get('HTTP_REFERER', 'accounts:wishlist'))


@login_required
def rewards(request):
    """User loyalty rewards page."""
    from .models import LoyaltyProgram, LoyaltyTransaction
    
    # Get or create loyalty program for user
    loyalty, created = LoyaltyProgram.objects.get_or_create(user=request.user)
    
    # Get recent transactions
    transactions = LoyaltyTransaction.objects.filter(loyalty=loyalty)[:10]
    
    # Tier information
    tier_info = {
        'bronze': {'discount': 0, 'points_multiplier': 1.0},
        'silver': {'discount': 5, 'points_multiplier': 1.25},
        'gold': {'discount': 10, 'points_multiplier': 1.5},
        'platinum': {'discount': 15, 'points_multiplier': 2.0},
    }
    
    context = {
        'loyalty': loyalty,
        'transactions': transactions,
        'tier_info': tier_info,
    }
    return render(request, 'accounts/rewards.html', context)


@login_required
def manage_addresses(request):
    """Manage user delivery addresses (Jumia-style)."""
    from shop.models import DeliveryRegion, DeliveryZone
    from django.db.models import Prefetch
    
    user = request.user
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'add' or action == 'update':
            address_id = request.POST.get('address_id')
            full_name = request.POST.get('full_name')
            phone = request.POST.get('phone')
            address_line_1 = request.POST.get('address_line_1')
            address_line_2 = request.POST.get('address_line_2', '')
            city = request.POST.get('city')
            region = request.POST.get('region')
            is_default = request.POST.get('is_default') == 'on'
            
            if not all([full_name, phone, address_line_1, city, region]):
                messages.error(request, 'Please fill in all required fields')
                return redirect('accounts:manage_addresses')
            
            if address_id:
                # Update existing address
                address = get_object_or_404(Address, id=address_id, user=user)
                address.full_name = full_name
                address.phone = phone
                address.address_line_1 = address_line_1
                address.address_line_2 = address_line_2
                address.city = city
                address.region = region
                address.is_default = is_default
                address.save()
                messages.success(request, 'Address updated successfully')
            else:
                # Create new address
                address = Address.objects.create(
                    user=user,
                    address_type='shipping',
                    full_name=full_name,
                    phone=phone,
                    address_line_1=address_line_1,
                    address_line_2=address_line_2,
                    city=city,
                    region=region,
                    is_default=is_default,
                )
                messages.success(request, 'Address added successfully')
        
        elif action == 'delete':
            address_id = request.POST.get('address_id')
            address = get_object_or_404(Address, id=address_id, user=user)
            address.delete()
            messages.success(request, 'Address deleted successfully')
        
        return redirect('accounts:manage_addresses')
    
    # Get user's addresses
    addresses = Address.objects.filter(user=user, address_type='shipping')
    
    # Get delivery zones for reference (no dropdown, just display in form)
    delivery_zones = DeliveryZone.objects.filter(is_active=True).order_by('region__order', 'order', 'name')
    
    context = {
        'addresses': addresses,
        'delivery_zones': delivery_zones,
    }
    return render(request, 'accounts/manage_addresses.html', context)


@login_required
def rewards(request):
    """User rewards and loyalty points page."""
    from accounts.models import LoyaltyProgram, LoyaltyTransaction, RewardProduct, RewardCoupon
    
    # Get user's loyalty program
    loyalty_program = LoyaltyProgram.objects.filter(user=request.user).first()
    
    # Get recent transactions
    transactions = LoyaltyTransaction.objects.filter(
        loyalty__user=request.user
    ).order_by('-created_at')[:20] if loyalty_program else []
    
    # Get all active rewards
    available_rewards = RewardProduct.objects.filter(is_active=True).order_by('points_required')
    
    # Get user's redeemed coupons
    user_coupons = RewardCoupon.objects.filter(user=request.user).order_by('-redeemed_at')
    
    context = {
        'loyalty': loyalty_program,
        'transactions': transactions,
        'available_rewards': available_rewards,
        'user_coupons': user_coupons,
        'tier_info': {
            'bronze': {'discount': 5, 'points_multiplier': 1},
            'silver': {'discount': 10, 'points_multiplier': 1.25},
            'gold': {'discount': 15, 'points_multiplier': 1.5},
            'platinum': {'discount': 20, 'points_multiplier': 2},
        }
    }
    return render(request, 'accounts/rewards.html', context)


@login_required
@require_POST
def redeem_reward(request):
    """Redeem a reward product for a coupon code."""
    from accounts.models import LoyaltyProgram, RewardProduct, RewardCoupon
    import uuid
    from datetime import timedelta
    from django.utils import timezone
    
    reward_id = request.POST.get('reward_id')
    
    try:
        reward = RewardProduct.objects.get(id=reward_id, is_active=True)
    except RewardProduct.DoesNotExist:
        messages.error(request, 'Reward not found or is no longer available')
        return redirect('accounts:rewards')
    
    # Get user's loyalty program
    loyalty = LoyaltyProgram.objects.filter(user=request.user).first()
    if not loyalty:
        messages.error(request, 'You need to make a purchase first to earn points')
        return redirect('accounts:rewards')
    
    # Check if user has enough points
    if loyalty.points < reward.points_required:
        messages.error(request, f'You need {reward.points_required - loyalty.points} more points to redeem this reward')
        return redirect('accounts:rewards')
    
    # Check if reward has max redemptions limit
    if reward.max_redemptions and reward.redeemed_count >= reward.max_redemptions:
        messages.error(request, 'This reward is no longer available - it has reached its redemption limit')
        return redirect('accounts:rewards')
    
    # Generate unique coupon code
    coupon_code = str(uuid.uuid4()).split('-')[0].upper()
    while RewardCoupon.objects.filter(coupon_code=coupon_code).exists():
        coupon_code = str(uuid.uuid4()).split('-')[0].upper()
    
    # Deduct points from loyalty account
    loyalty.points -= reward.points_required
    loyalty.save()
    
    # Create coupon record
    expires_at = timezone.now() + timedelta(days=90)  # 90 day expiration
    coupon = RewardCoupon.objects.create(
        user=request.user,
        reward_product=reward,
        coupon_code=coupon_code,
        points_redeemed=reward.points_required,
        discount_value=reward.voucher_amount,
        expires_at=expires_at,
        status='active',
    )
    
    # Record the redemption in loyalty transactions
    from accounts.models import LoyaltyTransaction
    LoyaltyTransaction.objects.create(
        loyalty=loyalty,
        transaction_type='redeem',
        points=reward.points_required,
        reason=f'Redeemed for {reward.name}'
    )
    
    # Increment redeemed count
    reward.redeemed_count += 1
    reward.save()
    
    messages.success(request, f'Congratulations! You redeemed {reward.name}. Your coupon code is: {coupon_code}')
    return redirect('accounts:rewards')


@login_required
def my_coupons(request):
    """Display user's redeemed coupons."""
    from accounts.models import RewardCoupon
    
    user_coupons = RewardCoupon.objects.filter(user=request.user).order_by('-redeemed_at')
    
    # Separate active and used/expired
    active_coupons = user_coupons.filter(status='active')
    used_coupons = user_coupons.exclude(status='active')
    
    context = {
        'active_coupons': active_coupons,
        'used_coupons': used_coupons,
    }
    return render(request, 'accounts/my_coupons.html', context)


@login_required
def referrals(request):
    """Display user's referral program information."""
    from accounts.models import LoyaltyProgram

    loyalty_program = LoyaltyProgram.objects.filter(user=request.user).first()

    # Get referred users
    referred_users = []
    referral_bonus_earned = 0
    if loyalty_program:
        referred_users = LoyaltyProgram.objects.filter(referred_by=request.user).select_related('user')
        # Calculate total referral bonus earned (500 points per referral)
        referral_bonus_earned = loyalty_program.referral_count * 500

    context = {
        'loyalty': loyalty_program,
        'referred_users': referred_users,
        'referral_bonus_earned': referral_bonus_earned,
    }
    return render(request, 'accounts/referrals.html', context)
