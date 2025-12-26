"""
Reward and loyalty program management views for admin dashboard.
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.views.decorators.http import require_POST
from django.http import JsonResponse
from django.db.models import Sum, Count, Q
from django.utils import timezone
from decimal import Decimal

from accounts.models import (
    LoyaltyProgram, LoyaltyTransaction, RewardProduct, 
    RewardSettings, RewardCoupon, User
)


@staff_member_required
def reward_dashboard(request):
    """Main rewards management dashboard."""
    
    # Get reward settings
    settings = RewardSettings.get_settings()
    
    # Statistics
    total_users_with_rewards = LoyaltyProgram.objects.count()
    total_points_issued = LoyaltyTransaction.objects.filter(
        transaction_type__in=['earn', 'bonus', 'referral']
    ).aggregate(total=Sum('points'))['total'] or 0
    
    total_points_redeemed = LoyaltyTransaction.objects.filter(
        transaction_type='redeem'
    ).aggregate(total=Sum('points'))['total'] or 0
    
    active_reward_products = RewardProduct.objects.filter(is_active=True).count()
    total_redemptions = RewardCoupon.objects.count()
    
    # Top performers
    top_users = LoyaltyProgram.objects.order_by('-lifetime_points')[:5]
    
    context = {
        'settings': settings,
        'total_users_with_rewards': total_users_with_rewards,
        'total_points_issued': total_points_issued,
        'total_points_redeemed': total_points_redeemed,
        'active_reward_products': active_reward_products,
        'total_redemptions': total_redemptions,
        'top_users': top_users,
    }
    return render(request, 'dashboard/rewards/dashboard.html', context)


@staff_member_required
def reward_settings(request):
    """Manage reward program settings."""
    
    settings = RewardSettings.get_settings()
    
    if request.method == 'POST':
        # Points earning rates
        settings.points_per_rupee = Decimal(request.POST.get('points_per_rupee', 1))
        settings.bonus_points_multiplier = Decimal(request.POST.get('bonus_points_multiplier', 1))
        
        # Referral settings
        settings.referral_signup_bonus = int(request.POST.get('referral_signup_bonus', 500))
        settings.referral_purchase_bonus = int(request.POST.get('referral_purchase_bonus', 500))
        settings.referral_purchase_multiplier = Decimal(request.POST.get('referral_purchase_multiplier', 0.05))
        
        # Tier thresholds
        settings.silver_threshold = int(request.POST.get('silver_threshold', 1000))
        settings.gold_threshold = int(request.POST.get('gold_threshold', 5000))
        settings.platinum_threshold = int(request.POST.get('platinum_threshold', 10000))
        
        # Tier discounts
        settings.bronze_discount = int(request.POST.get('bronze_discount', 0))
        settings.silver_discount = int(request.POST.get('silver_discount', 5))
        settings.gold_discount = int(request.POST.get('gold_discount', 10))
        settings.platinum_discount = int(request.POST.get('platinum_discount', 15))
        
        # Tier multipliers
        settings.bronze_multiplier = Decimal(request.POST.get('bronze_multiplier', 1))
        settings.silver_multiplier = Decimal(request.POST.get('silver_multiplier', 1.25))
        settings.gold_multiplier = Decimal(request.POST.get('gold_multiplier', 1.5))
        settings.platinum_multiplier = Decimal(request.POST.get('platinum_multiplier', 2.0))
        
        # Other bonuses
        settings.review_points = int(request.POST.get('review_points', 50))
        settings.birthday_bonus = int(request.POST.get('birthday_bonus', 200))
        settings.points_expiration_days = int(request.POST.get('points_expiration_days', 0))
        settings.max_points = int(request.POST.get('max_points', 0))
        
        settings.save()
        messages.success(request, 'Reward settings updated successfully!')
        return redirect('dashboard:reward_settings')
    
    context = {'settings': settings}
    return render(request, 'dashboard/rewards/settings.html', context)


@staff_member_required
def manage_reward_products(request):
    """List and manage reward products."""
    
    products = RewardProduct.objects.all()
    
    # Filters
    reward_type = request.GET.get('type')
    status = request.GET.get('status')
    search = request.GET.get('q')
    
    if reward_type:
        products = products.filter(reward_type=reward_type)
    if status == 'active':
        products = products.filter(is_active=True)
    elif status == 'inactive':
        products = products.filter(is_active=False)
    if search:
        products = products.filter(name__icontains=search)
    
    context = {
        'products': products,
        'reward_type': reward_type,
        'status': status,
    }
    return render(request, 'dashboard/rewards/products_list.html', context)


@staff_member_required
def create_reward_product(request):
    """Create a new reward product."""
    
    if request.method == 'POST':
        try:
            reward_product = RewardProduct(
                name=request.POST.get('name'),
                description=request.POST.get('description'),
                reward_type='voucher',  # Simplified: all rewards are vouchers/coupons
                points_required=int(request.POST.get('required_points')),
                voucher_amount=Decimal(request.POST.get('voucher_amount', 0)),
                is_active=request.POST.get('is_active') == 'on',
            )
            
            if request.POST.get('max_redemptions'):
                reward_product.max_redemptions = int(request.POST.get('max_redemptions'))
            
            reward_product.save()
            messages.success(request, f'Reward "{reward_product.name}" created successfully!')
            return redirect('dashboard:manage_reward_products')
        
        except Exception as e:
            messages.error(request, f'Error creating reward: {str(e)}')
    
    context = {}
    return render(request, 'dashboard/rewards/product_form.html', context)


@staff_member_required
def edit_reward_product(request, pk):
    """Edit a reward product."""
    
    product = get_object_or_404(RewardProduct, pk=pk)
    
    if request.method == 'POST':
        try:
            product.name = request.POST.get('name')
            product.description = request.POST.get('description')
            product.points_required = int(request.POST.get('required_points'))
            product.voucher_amount = Decimal(request.POST.get('voucher_amount', 0))
            product.is_active = request.POST.get('is_active') == 'on'
            
            if request.POST.get('max_redemptions'):
                product.max_redemptions = int(request.POST.get('max_redemptions'))
            else:
                product.max_redemptions = None
            
            product.save()
            messages.success(request, f'Reward "{product.name}" updated successfully!')
            return redirect('dashboard:manage_reward_products')
        
        except Exception as e:
            messages.error(request, f'Error updating reward: {str(e)}')
    
    context = {'product': product}
    return render(request, 'dashboard/rewards/product_form.html', context)


@staff_member_required
@require_POST
def delete_reward_product(request, pk):
    """Delete a reward product."""
    
    reward_product = get_object_or_404(RewardProduct, pk=pk)
    name = reward_product.name
    reward_product.delete()
    messages.success(request, f'Reward product "{name}" deleted successfully!')
    return redirect('dashboard:manage_reward_products')


@staff_member_required
def user_loyalty_details(request, user_id):
    """View detailed loyalty information for a specific user."""
    
    user = get_object_or_404(User, pk=user_id)
    loyalty, created = LoyaltyProgram.objects.get_or_create(user=user)
    
    # Calculate statistics
    total_earned = LoyaltyTransaction.objects.filter(
        loyalty=loyalty,
        transaction_type__in=['earn', 'bonus', 'referral']
    ).aggregate(total=Sum('points'))['total'] or 0
    
    total_redeemed = LoyaltyTransaction.objects.filter(
        loyalty=loyalty,
        transaction_type='redeem'
    ).aggregate(total=Sum('points'))['total'] or 0
    
    transactions = LoyaltyTransaction.objects.filter(loyalty=loyalty).order_by('-created_at')[:30]
    redeemed_coupons = RewardCoupon.objects.filter(loyalty_program=loyalty).order_by('-created_at')
    
    # Referral information
    referral_code = loyalty.referral_code
    referral_count = LoyaltyProgram.objects.filter(referred_by=loyalty).count()
    referral_points = LoyaltyTransaction.objects.filter(
        loyalty=loyalty,
        transaction_type='referral'
    ).aggregate(total=Sum('points'))['total'] or 0
    
    referral_url = f"{request.build_absolute_uri('/')}?ref={referral_code}" if referral_code else None
    
    context = {
        'user': user,
        'loyalty': loyalty,
        'total_earned': total_earned,
        'total_redeemed': total_redeemed,
        'transactions': transactions,
        'redeemed_coupons': redeemed_coupons,
        'referral_code': referral_code,
        'referral_url': referral_url,
        'referral_count': referral_count,
        'referral_points': referral_points,
    }
    return render(request, 'dashboard/rewards/user_loyalty.html', context)


@staff_member_required
@require_POST
def add_user_points(request, user_id):
    """Manually add points to a user's account."""
    
    user = get_object_or_404(User, pk=user_id)
    loyalty, _ = LoyaltyProgram.objects.get_or_create(user=user)
    
    try:
        points = int(request.POST.get('points', 0))
        reason = request.POST.get('reason', 'Manual adjustment')
        
        if points > 0:
            loyalty.add_points(points, reason)
            messages.success(request, f'Added {points} points to {user.email}')
        else:
            messages.error(request, 'Points must be greater than 0')
    
    except Exception as e:
        messages.error(request, f'Error adding points: {str(e)}')
    
    return redirect('dashboard:user_loyalty_details', user_id=user_id)


@staff_member_required
@require_POST
def deduct_user_points(request, user_id):
    """Manually deduct points from a user's account."""
    
    user = get_object_or_404(User, pk=user_id)
    loyalty, _ = LoyaltyProgram.objects.get_or_create(user=user)
    
    try:
        points = int(request.POST.get('points', 0))
        reason = request.POST.get('reason', 'Manual deduction')
        
        if points > 0:
            success = loyalty.redeem_points(points, reason)
            if success:
                messages.success(request, f'Deducted {points} points from {user.email}')
            else:
                messages.error(request, 'User does not have enough points')
        else:
            messages.error(request, 'Points must be greater than 0')
    
    except Exception as e:
        messages.error(request, f'Error deducting points: {str(e)}')
    
    return redirect('dashboard:user_loyalty_details', user_id=user_id)


@staff_member_required
def loyalty_reports(request):
    """Generate loyalty program reports."""
    
    # Date filtering
    from datetime import timedelta
    end_date = timezone.now()
    start_date = end_date - timedelta(days=30)
    
    if request.GET.get('start_date'):
        from datetime import datetime
        start_date = datetime.strptime(request.GET.get('start_date'), '%Y-%m-%d')
    if request.GET.get('end_date'):
        from datetime import datetime
        end_date = datetime.strptime(request.GET.get('end_date'), '%Y-%m-%d')
    
    # Summary stats
    stats = {
        'total_issued': LoyaltyTransaction.objects.filter(
            created_at__range=[start_date, end_date],
            transaction_type__in=['earn', 'bonus', 'referral']
        ).aggregate(total=Sum('points'))['total'] or 0,
        'total_redeemed': LoyaltyTransaction.objects.filter(
            created_at__range=[start_date, end_date],
            transaction_type='redeem'
        ).aggregate(total=Sum('points'))['total'] or 0,
        'active_users': LoyaltyProgram.objects.filter(points__gt=0).count(),
        'avg_points': LoyaltyProgram.objects.aggregate(avg=Sum('points') / Count('id', filter=Q(points__gt=0)) or 1)['avg'] or 0,
    }
    
    # Tier distribution
    tier_counts = LoyaltyProgram.objects.values('tier').annotate(count=Count('id')).order_by('tier')
    total_users = LoyaltyProgram.objects.count()
    tier_distribution = [
        (t['tier'], t['count'], (t['count'] / total_users * 100) if total_users else 0)
        for t in tier_counts
    ]
    
    # Top earners
    top_earners = LoyaltyProgram.objects.annotate(
        points_earned=Sum(
            'transactions__points',
            filter=Q(
                transactions__created_at__range=[start_date, end_date],
                transactions__transaction_type__in=['earn', 'bonus', 'referral']
            )
        )
    ).order_by('-points_earned')[:10]
    
    # Recent coupons
    recent_coupons = RewardCoupon.objects.filter(
        redeemed_at__range=[start_date, end_date]
    ).order_by('-redeemed_at')[:20]
    
    # Transaction types
    transaction_types = []
    for trans_type, _ in LoyaltyTransaction.TYPE_CHOICES:
        total = LoyaltyTransaction.objects.filter(
            transaction_type=trans_type,
            created_at__range=[start_date, end_date]
        ).aggregate(total=Sum('points'))['total'] or 0
        transaction_types.append((trans_type, total))
    
    context = {
        'stats': stats,
        'tier_distribution': tier_distribution,
        'top_earners': top_earners,
        'recent_coupons': recent_coupons,
        'transaction_types': transaction_types,
    }
    return render(request, 'dashboard/rewards/reports.html', context)
