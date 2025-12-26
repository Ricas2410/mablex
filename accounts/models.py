from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.utils.translation import gettext_lazy as _
from django.utils import timezone


class UserManager(BaseUserManager):
    """Custom user manager where email is the unique identifier."""
    
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError(_('The Email field must be set'))
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user
    
    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        
        if extra_fields.get('is_staff') is not True:
            raise ValueError(_('Superuser must have is_staff=True.'))
        if extra_fields.get('is_superuser') is not True:
            raise ValueError(_('Superuser must have is_superuser=True.'))
        
        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    """Custom User model using email as the primary identifier."""
    
    username = None
    email = models.EmailField(_('email address'), unique=True)
    first_name = models.CharField(_('first name'), max_length=150)
    last_name = models.CharField(_('last name'), max_length=150)
    phone = models.CharField(_('phone number'), max_length=20, blank=True)
    date_joined = models.DateTimeField(_('date joined'), auto_now_add=True)
    is_active = models.BooleanField(_('active'), default=True)
    
    # Newsletter subscription
    subscribed_to_newsletter = models.BooleanField(default=False)
    
    # Preferred delivery zone for faster checkout
    preferred_delivery_zone = models.ForeignKey(
        'shop.DeliveryZone',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='preferred_users'
    )
    
    # Referral signup tracking
    referral_code_used = models.CharField(max_length=50, blank=True, null=True, help_text="Referral code used during signup")
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name']
    
    objects = UserManager()
    
    class Meta:
        verbose_name = _('user')
        verbose_name_plural = _('users')
    
    def __str__(self):
        return self.email
    
    def get_full_name(self):
        return f"{self.first_name} {self.last_name}".strip()
    
    def get_short_name(self):
        return self.first_name


class Address(models.Model):
    """User delivery/billing addresses."""
    
    ADDRESS_TYPE_CHOICES = [
        ('shipping', 'Delivery'),  # 'shipping' kept for backward compatibility
        ('billing', 'Billing'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='addresses')
    address_type = models.CharField(max_length=10, choices=ADDRESS_TYPE_CHOICES, default='shipping')
    full_name = models.CharField(max_length=200)
    phone = models.CharField(max_length=20)
    address_line_1 = models.CharField(max_length=255)
    address_line_2 = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100, blank=True)
    region = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, default='Ghana')
    postal_code = models.CharField(max_length=20, blank=True)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = 'Addresses'
        ordering = ['-is_default', '-created_at']
    
    def __str__(self):
        return f"{self.full_name} - {self.city or 'N/A'}, {self.region or 'N/A'}"
    
    def save(self, *args, **kwargs):
        # If this is set as default, remove default from other addresses of same type
        if self.is_default:
            Address.objects.filter(
                user=self.user, 
                address_type=self.address_type, 
                is_default=True
            ).exclude(id=self.id).update(is_default=False)
        super().save(*args, **kwargs)


class Wishlist(models.Model):
    """User wishlist for products."""
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='wishlists')
    product = models.ForeignKey('shop.Product', on_delete=models.CASCADE)
    added_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('user', 'product')
        ordering = ['-added_at']
    
    def __str__(self):
        return f"{self.user.email} - {self.product.name}"


class NewsletterSubscriber(models.Model):
    """Newsletter subscribers (both registered and guest users)."""
    
    email = models.EmailField(unique=True)
    subscribed_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return self.email


class LoyaltyProgram(models.Model):
    """User loyalty/rewards program."""
    
    TIER_CHOICES = [
        ('bronze', 'Bronze'),
        ('silver', 'Silver'),
        ('gold', 'Gold'),
        ('platinum', 'Platinum'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='loyalty')
    points = models.PositiveIntegerField(default=0)
    lifetime_points = models.PositiveIntegerField(default=0)
    tier = models.CharField(max_length=20, choices=TIER_CHOICES, default='bronze')
    
    # Referral tracking
    referral_code = models.CharField(max_length=20, unique=True)
    referred_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='referrals'
    )
    referral_count = models.PositiveIntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = 'Loyalty programs'
    
    def __str__(self):
        return f"{self.user.email} - {self.points} points ({self.tier})"
    
    def save(self, *args, **kwargs):
        if not self.referral_code:
            import secrets
            self.referral_code = secrets.token_urlsafe(8).upper()[:8]
        # Auto-update tier based on lifetime points
        self.tier = self.calculate_tier()
        super().save(*args, **kwargs)
    
    def calculate_tier(self):
        """Calculate tier based on lifetime points."""
        if self.lifetime_points >= 10000:
            return 'platinum'
        elif self.lifetime_points >= 5000:
            return 'gold'
        elif self.lifetime_points >= 1000:
            return 'silver'
        return 'bronze'
    
    def add_points(self, points, reason=''):
        """Add points and log the transaction."""
        self.points += points
        self.lifetime_points += points
        self.save()
        
        LoyaltyTransaction.objects.create(
            loyalty=self,
            points=points,
            transaction_type='earn',
            reason=reason
        )
    
    def redeem_points(self, points, reason=''):
        """Redeem points for discount."""
        if points > self.points:
            return False
        
        self.points -= points
        self.save()
        
        LoyaltyTransaction.objects.create(
            loyalty=self,
            points=points,
            transaction_type='redeem',
            reason=reason
        )
        return True
    
    @property
    def points_value(self):
        """Convert points to currency (100 points = GH₵1)."""
        return self.points / 100
    
    @property
    def tier_benefits(self):
        """Get benefits for current tier."""
        benefits = {
            'bronze': {'discount': 0, 'points_multiplier': 1.0},
            'silver': {'discount': 5, 'points_multiplier': 1.25},
            'gold': {'discount': 10, 'points_multiplier': 1.5},
            'platinum': {'discount': 15, 'points_multiplier': 2.0},
        }
        return benefits.get(self.tier, benefits['bronze'])


class LoyaltyTransaction(models.Model):
    """Track loyalty point transactions."""
    
    TYPE_CHOICES = [
        ('earn', 'Earned'),
        ('redeem', 'Redeemed'),
        ('expire', 'Expired'),
        ('bonus', 'Bonus'),
        ('referral', 'Referral Bonus'),
    ]
    
    loyalty = models.ForeignKey(LoyaltyProgram, on_delete=models.CASCADE, related_name='transactions')
    points = models.IntegerField()
    transaction_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    reason = models.CharField(max_length=255, blank=True)
    order = models.ForeignKey(
        'orders.Order', on_delete=models.SET_NULL, null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.transaction_type}: {self.points} points"


class Notification(models.Model):
    """User notifications for orders and updates."""
    
    NOTIFICATION_TYPES = [
        ('order_placed', 'Order Placed'),
        ('order_confirmed', 'Order Confirmed'),
        ('order_processing', 'Order Processing'),
        ('order_shipped', 'Order Shipped'),
        ('order_delivered', 'Order Delivered'),
        ('order_cancelled', 'Order Cancelled'),
        ('payment_received', 'Payment Received'),
        ('payment_failed', 'Payment Failed'),
        ('promotion', 'Promotion'),
        ('price_drop', 'Price Drop'),
        ('back_in_stock', 'Back in Stock'),
        ('general', 'General'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=30, choices=NOTIFICATION_TYPES, default='general')
    title = models.CharField(max_length=200)
    message = models.TextField()
    link = models.CharField(max_length=500, blank=True)
    order = models.ForeignKey('orders.Order', on_delete=models.SET_NULL, null=True, blank=True)
    is_read = models.BooleanField(default=False)
    email_sent = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.email}: {self.title}"
    
    @classmethod
    def create_order_notification(cls, user, order, notification_type, title, message):
        """Helper method to create order-related notifications."""
        return cls.objects.create(
            user=user,
            notification_type=notification_type,
            title=title,
            message=message,
            link=f"/account/orders/{order.order_number}/",
            order=order
        )

class RewardProduct(models.Model):
    """Products/items that users can redeem with loyalty points."""
    
    REWARD_TYPE_CHOICES = [
        ('discount', 'Discount Coupon'),
        ('free_delivery', 'Free Delivery'),
        ('product', 'Product'),
        ('voucher', 'Gift Voucher'),
    ]
    
    name = models.CharField(max_length=255)
    description = models.TextField()
    reward_type = models.CharField(max_length=20, choices=REWARD_TYPE_CHOICES)
    points_required = models.PositiveIntegerField(help_text="Points needed to redeem this reward")
    
    # For discount rewards
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, help_text="Discount amount in GH₵")
    discount_percentage = models.PositiveIntegerField(null=True, blank=True, help_text="Discount percentage (0-100)")
    
    # For free delivery
    free_delivery_value = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, help_text="Value of free delivery in GH₵")
    
    # For vouchers
    voucher_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, help_text="Voucher amount in GH₵")
    
    # For products
    product = models.ForeignKey('shop.Product', on_delete=models.SET_NULL, null=True, blank=True)
    quantity = models.PositiveIntegerField(default=1)
    
    # Display and stock
    image = models.ImageField(upload_to='rewards/', null=True, blank=True)
    is_active = models.BooleanField(default=True)
    max_redemptions = models.PositiveIntegerField(null=True, blank=True, help_text="Leave blank for unlimited")
    redeemed_count = models.PositiveIntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = 'Reward Products'
    
    def __str__(self):
        return f"{self.name} ({self.points_required} points)"
    
    @property
    def is_available(self):
        """Check if reward is still available."""
        if not self.is_active:
            return False
        if self.max_redemptions and self.redeemed_count >= self.max_redemptions:
            return False
        return True


class RewardSettings(models.Model):
    """Global rewards program settings."""
    
    # Points earning rates
    points_per_rupee = models.DecimalField(max_digits=5, decimal_places=2, default=1, help_text="Points earned per GH₵1 spent")
    bonus_points_multiplier = models.DecimalField(max_digits=5, decimal_places=2, default=1, help_text="Multiplier for bonus points")
    
    # Referral settings
    referral_signup_bonus = models.PositiveIntegerField(default=500, help_text="Points given when someone signs up with your code")
    referral_purchase_bonus = models.PositiveIntegerField(default=500, help_text="Points given when referral makes first purchase")
    referral_purchase_multiplier = models.DecimalField(max_digits=5, decimal_places=2, default=0.05, help_text="Multiplier of purchase amount for referral bonus")
    
    # Tier thresholds
    silver_threshold = models.PositiveIntegerField(default=1000)
    gold_threshold = models.PositiveIntegerField(default=5000)
    platinum_threshold = models.PositiveIntegerField(default=10000)
    
    # Tier benefits
    bronze_discount = models.PositiveIntegerField(default=0, help_text="Discount percentage for bronze tier")
    silver_discount = models.PositiveIntegerField(default=5, help_text="Discount percentage for silver tier")
    gold_discount = models.PositiveIntegerField(default=10, help_text="Discount percentage for gold tier")
    platinum_discount = models.PositiveIntegerField(default=15, help_text="Discount percentage for platinum tier")
    
    bronze_multiplier = models.DecimalField(max_digits=5, decimal_places=2, default=1)
    silver_multiplier = models.DecimalField(max_digits=5, decimal_places=2, default=1.25)
    gold_multiplier = models.DecimalField(max_digits=5, decimal_places=2, default=1.5)
    platinum_multiplier = models.DecimalField(max_digits=5, decimal_places=2, default=2.0)
    
    # Review bonus
    review_points = models.PositiveIntegerField(default=50, help_text="Points given for approved reviews")
    
    # Birthday bonus
    birthday_bonus = models.PositiveIntegerField(default=200, help_text="Points given on user's birthday")
    
    # Points expiration (in days, 0 = never)
    points_expiration_days = models.PositiveIntegerField(default=0, help_text="Days before points expire (0 = never)")
    
    # Maximum points that can be accumulated
    max_points = models.PositiveIntegerField(default=0, help_text="Maximum points user can hold (0 = unlimited)")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = 'Reward Settings'
    
    def __str__(self):
        return 'Reward Settings'
    
    @classmethod
    def get_settings(cls):
        """Get or create the singleton settings object."""
        settings, created = cls.objects.get_or_create(pk=1)
        return settings


class RewardCoupon(models.Model):
    """Coupons redeemed from reward points."""
    
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('used', 'Used'),
        ('expired', 'Expired'),
        ('cancelled', 'Cancelled'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reward_coupons')
    reward_product = models.ForeignKey(RewardProduct, on_delete=models.CASCADE)
    coupon_code = models.CharField(max_length=50, unique=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    points_redeemed = models.PositiveIntegerField()
    discount_value = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    used_in_order = models.ForeignKey('orders.Order', on_delete=models.SET_NULL, null=True, blank=True)
    
    redeemed_at = models.DateTimeField(auto_now_add=True)
    used_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-redeemed_at']
    
    def __str__(self):
        return f"{self.coupon_code} - {self.user.email}"
    
    def can_be_used_by(self, user):
        """Check if coupon can be used by a specific user."""
        return self.user == user and self.status == 'active' and not self.is_expired
    
    def mark_as_used(self, order=None):
        """Mark coupon as used."""
        from django.utils import timezone
        self.status = 'used'
        self.used_at = timezone.now()
        if order:
            self.used_in_order = order
        self.save()
    
    @property
    def is_expired(self):
        """Check if coupon has expired."""
        if self.expires_at and timezone.now() > self.expires_at:
            return True
        return False
    
    @property
    def is_used(self):
        """Check if coupon has been used."""
        return self.status == 'used' or self.used_at is not None
