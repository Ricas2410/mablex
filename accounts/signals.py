from django.dispatch import receiver
from django.db.models.signals import post_save
from allauth.account.signals import user_logged_in
from cart.models import Cart


@receiver(post_save, sender='accounts.User')
def create_loyalty_program(sender, instance, created, **kwargs):
    """
    Automatically create a LoyaltyProgram when a new user is created.
    """
    if created:
        from accounts.models import LoyaltyProgram, LoyaltyTransaction
        from dashboard.models import SiteSettings
        import uuid
        
        # Generate unique referral code
        referral_code = str(uuid.uuid4()).split('-')[0].upper()
        while LoyaltyProgram.objects.filter(referral_code=referral_code).exists():
            referral_code = str(uuid.uuid4()).split('-')[0].upper()
        
        # Create loyalty program
        loyalty, created = LoyaltyProgram.objects.get_or_create(
            user=instance,
            defaults={'referral_code': referral_code}
        )
        
        # Handle referral code if provided during signup
        # Check if user was created with a referral code
        if hasattr(instance, 'referral_code_used') and instance.referral_code_used:
            try:
                referrer_loyalty = LoyaltyProgram.objects.get(referral_code=instance.referral_code_used)
                loyalty.referred_by = referrer_loyalty.user
                loyalty.save()
                
                # Get site settings for referral bonus
                try:
                    site_settings = SiteSettings.get_settings()
                    referral_bonus = getattr(site_settings, 'referral_signup_bonus', 500)
                except:
                    referral_bonus = 500
                
                # Give bonus points to referrer
                referrer_loyalty.add_points(referral_bonus, f'Referral bonus for {instance.email}')
                
                # Give bonus points to new user
                loyalty.add_points(referral_bonus, f'Signup bonus from {referrer_loyalty.user.email}')
                
            except LoyaltyProgram.DoesNotExist:
                # Invalid referral code, just ignore
                pass


@receiver(user_logged_in)
def merge_cart_on_login(sender, request, user, **kwargs):
    """
    Merge the session cart with the user's cart when they log in.
    This ensures any items added before login are preserved.
    """
    session_key = request.session.session_key
    
    if not session_key:
        return
    
    try:
        # Get or create user's cart
        user_cart, created = Cart.objects.get_or_create(user=user)
        
        # Try to find session cart
        try:
            session_cart = Cart.objects.get(session_key=session_key, user__isnull=True)
        except Cart.DoesNotExist:
            return
        
        # Merge session cart items into user cart
        for item in session_cart.items.all():
            # Check if product already in user cart
            existing_item = user_cart.items.filter(
                product=item.product,
                variation=item.variation
            ).first()
            
            if existing_item:
                # Update quantity
                existing_item.quantity += item.quantity
                existing_item.save()
            else:
                # Move item to user cart
                item.cart = user_cart
                item.save()
        
        # Transfer coupon if user cart doesn't have one
        if session_cart.coupon and not user_cart.coupon:
            user_cart.coupon = session_cart.coupon
            user_cart.save()
        
        # Delete the session cart
        session_cart.delete()
        
    except Exception as e:
        # Log the error but don't break the login flow
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Error merging cart on login: {e}")
