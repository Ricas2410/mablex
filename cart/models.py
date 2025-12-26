from django.db import models
from django.conf import settings
from decimal import Decimal


class Cart(models.Model):
    """Shopping cart - can be linked to user or session."""
    
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        null=True, 
        blank=True,
        related_name='cart'
    )
    session_key = models.CharField(max_length=255, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-updated_at']
    
    def __str__(self):
        if self.user:
            return f"Cart for {self.user.email}"
        return f"Cart (Session: {self.session_key[:8]}...)"
    
    @property
    def items_count(self):
        return sum(item.quantity for item in self.items.all())
    
    @property
    def subtotal(self):
        return sum(item.total_price for item in self.items.all())
    
    def get_total(self, discount=Decimal('0')):
        return max(self.subtotal - discount, Decimal('0'))
    
    def clear(self):
        self.items.all().delete()


class CartItem(models.Model):
    """Individual items in the shopping cart."""
    
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey('shop.Product', on_delete=models.CASCADE)
    variation = models.ForeignKey('shop.ProductVariation', on_delete=models.SET_NULL, null=True, blank=True)
    quantity = models.PositiveIntegerField(default=1)
    added_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('cart', 'product', 'variation')
        ordering = ['-added_at']
    
    def __str__(self):
        name = self.product.name
        if self.variation:
            name += f" - {self.variation.get_display_name()}"
        return f"{name} x {self.quantity}"
    
    def get_variation_display(self):
        """Get formatted variation details for display."""
        if not self.variation:
            return None
        return self.variation.get_display_name()
    
    @property
    def unit_price(self):
        if self.variation and self.variation.price:
            return self.variation.price
        return self.product.price
    
    @property
    def total_price(self):
        return self.unit_price * self.quantity
    
    def get_stock(self):
        """Get available stock for this item."""
        if self.variation:
            return self.variation.stock
        return self.product.stock
    
    def is_available(self):
        """Check if requested quantity is available."""
        if not self.product.track_inventory:
            return True
        return self.quantity <= self.get_stock()


class AbandonedCart(models.Model):
    """Track abandoned carts for recovery emails."""
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('email_sent', 'Email Sent'),
        ('recovered', 'Recovered'),
        ('expired', 'Expired'),
    ]
    
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='abandoned_records')
    email = models.EmailField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # Email tracking
    reminder_1_sent = models.DateTimeField(null=True, blank=True)
    reminder_2_sent = models.DateTimeField(null=True, blank=True)
    reminder_3_sent = models.DateTimeField(null=True, blank=True)
    
    # Recovery tracking
    recovery_token = models.CharField(max_length=64, unique=True)
    recovered_at = models.DateTimeField(null=True, blank=True)
    
    # Discount offered
    discount_code = models.CharField(max_length=50, blank=True)
    discount_percentage = models.PositiveIntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = 'Abandoned carts'
    
    def __str__(self):
        return f"Abandoned cart for {self.email}"
    
    def save(self, *args, **kwargs):
        if not self.recovery_token:
            import secrets
            self.recovery_token = secrets.token_urlsafe(32)
        super().save(*args, **kwargs)
    
    @property
    def cart_value(self):
        return self.cart.subtotal
    
    @classmethod
    def check_abandoned_carts(cls):
        """Find and mark abandoned carts (carts not updated in 1 hour with items)."""
        from django.utils import timezone
        from datetime import timedelta
        
        cutoff = timezone.now() - timedelta(hours=1)
        
        # Find carts with items that haven't been updated
        abandoned = Cart.objects.filter(
            updated_at__lt=cutoff,
            items__isnull=False
        ).exclude(
            abandoned_records__status__in=['pending', 'email_sent']
        ).distinct()
        
        for cart in abandoned:
            # Get email from user or skip session carts without email
            email = None
            if cart.user:
                email = cart.user.email
            
            if email:
                cls.objects.get_or_create(
                    cart=cart,
                    email=email,
                    defaults={'status': 'pending'}
                )
