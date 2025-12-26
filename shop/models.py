from django.db import models
from django.urls import reverse
from django.conf import settings
from django.utils.text import slugify
from django.core.validators import MinValueValidator, MaxValueValidator
from decimal import Decimal


class Category(models.Model):
    """Product categories with optional parent for hierarchy."""
    
    CATEGORY_TYPES = [
        ('perfumes', 'Perfumes'),
        ('creams', 'Body Creams & Lotions'),
        ('clothes', 'Clothing'),
        ('footwear', 'Footwear'),
        ('electronics', 'Electronics'),
        ('accessories', 'Accessories'),
        ('general', 'General'),
    ]
    
    # Default variant attributes per category type
    DEFAULT_VARIANT_ATTRIBUTES = {
        'clothes': ['size', 'color'],
        'footwear': ['size', 'color'],
        'electronics': ['storage', 'color', 'ram'],
        'perfumes': ['volume'],
        'creams': ['volume'],
        'accessories': ['color', 'material'],
        'general': ['color'],
    }
    
    # Categories that typically require gender selection
    GENDER_REQUIRED_TYPES = ['clothes', 'footwear', 'perfumes', 'accessories']
    
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True)
    category_type = models.CharField(max_length=20, choices=CATEGORY_TYPES, default='general')
    parent = models.ForeignKey(
        'self', 
        on_delete=models.CASCADE, 
        null=True, 
        blank=True, 
        related_name='children'
    )
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='categories/', blank=True)
    is_active = models.BooleanField(default=True)
    order = models.IntegerField(default=0)
    # Custom variant attributes - overrides defaults
    variant_attributes = models.JSONField(
        default=list, 
        blank=True,
        help_text="List of attribute names for product variants (e.g., ['size', 'color', 'storage'])"
    )
    # Gender configuration
    requires_gender = models.BooleanField(
        default=False,
        help_text="Whether products in this category should have gender selection"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = 'Categories'
        ordering = ['order', 'name']
    
    def __str__(self):
        if self.parent:
            return f"{self.parent.name} > {self.name}"
        return self.name
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)
    
    def get_absolute_url(self):
        return reverse('shop:category', kwargs={'slug': self.slug})
    
    @property
    def products_count(self):
        return self.products.filter(is_active=True).count()
    
    def get_variant_attributes(self):
        """Get the variant attributes for this category."""
        if self.variant_attributes:
            return self.variant_attributes
        return self.DEFAULT_VARIANT_ATTRIBUTES.get(self.category_type, ['color'])
    
    @property
    def supports_variants(self):
        """Check if this category supports product variants."""
        return self.category_type in ['clothes', 'footwear', 'electronics', 'accessories']


class Brand(models.Model):
    """Product brands with category associations."""
    
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True)
    logo = models.ImageField(upload_to='brands/', blank=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    
    # Category associations for filtering
    categories = models.ManyToManyField(
        'Category',
        related_name='brands',
        blank=True,
        help_text="Categories this brand belongs to. Leave empty for general/all categories."
    )
    
    class Meta:
        ordering = ['name']
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)
    
    @classmethod
    def get_for_category(cls, category):
        """Get brands for a specific category."""
        if not category:
            return cls.objects.filter(is_active=True)
        # Get brands that have this category OR have no categories (general brands)
        return cls.objects.filter(
            is_active=True
        ).filter(
            models.Q(categories=category) | 
            models.Q(categories__category_type=category.category_type) |
            models.Q(categories__isnull=True)
        ).distinct()


class Product(models.Model):
    """Main product model with category-specific fields."""
    
    GENDER_CHOICES = [
        ('unisex', 'Unisex'),
        ('men', 'Men'),
        ('women', 'Women'),
        ('kids', 'Kids'),
    ]
    
    DELIVERY_CATEGORY_CHOICES = [
        ('small', 'Small (shoes, dresses, phones)'),
        ('medium', 'Medium (microwaves, fans)'),
        ('large', 'Large (fridges, washing machines)'),
    ]
    
    # Basic fields
    name = models.CharField(max_length=300)
    slug = models.SlugField(max_length=300, unique=True)
    sku = models.CharField(max_length=50, unique=True)
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='products')
    brand = models.ForeignKey(Brand, on_delete=models.SET_NULL, null=True, blank=True, related_name='products')
    
    # Delivery category for shipping cost calculation
    delivery_category = models.CharField(
        max_length=10, 
        choices=DELIVERY_CATEGORY_CHOICES, 
        default='small',
        help_text="Product size category for delivery cost calculation"
    )
    
    # Pricing
    price = models.DecimalField(max_digits=10, decimal_places=2)
    compare_at_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True,
                                           help_text="Original price before discount")
    cost_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True,
                                     help_text="Cost price for profit calculation")
    
    # Descriptions
    short_description = models.CharField(max_length=500, blank=True)
    description = models.TextField()
    
    # Main image
    image = models.ImageField(upload_to='products/')
    
    # Inventory
    stock = models.PositiveIntegerField(default=0)
    low_stock_threshold = models.PositiveIntegerField(default=5)
    track_inventory = models.BooleanField(default=True)
    
    # Category-specific fields
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, default='unisex',
                              help_text="For clothing/footwear")
    specifications = models.JSONField(null=True, blank=True, 
                                      help_text="For electronics - specs like screen size, battery, etc.")
    volume_ml = models.PositiveIntegerField(null=True, blank=True,
                                            help_text="For perfumes/creams - volume in ml")
    material = models.CharField(max_length=200, blank=True,
                                help_text="For clothing/footwear - material composition")
    warranty_months = models.PositiveIntegerField(null=True, blank=True,
                                                  help_text="For electronics - warranty period")
    
    # SEO
    meta_title = models.CharField(max_length=200, blank=True)
    meta_description = models.CharField(max_length=500, blank=True)
    
    # Status
    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    is_trending = models.BooleanField(default=False)
    is_flash_sale = models.BooleanField(default=False, help_text="Include in Flash Sales section")
    is_deal = models.BooleanField(default=False, help_text="Include in Deals section")
    is_pay_on_delivery = models.BooleanField(default=False, help_text="Product supports Pay on Delivery")
    
    # Clothing/Footwear sizes (JSON list of available sizes)
    available_sizes = models.JSONField(default=list, blank=True, 
                                       help_text="Available sizes for clothing/footwear e.g. ['S', 'M', 'L'] or ['40', '41', '42']")
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Views count for recommendations
    views_count = models.PositiveIntegerField(default=0)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)
    
    def get_absolute_url(self):
        return reverse('shop:product_detail', kwargs={'slug': self.slug})
    
    @property
    def is_on_sale(self):
        return self.compare_at_price and self.compare_at_price > self.price
    
    @property
    def discount_percentage(self):
        if self.is_on_sale:
            discount = ((self.compare_at_price - self.price) / self.compare_at_price) * 100
            return round(discount)
        return 0
    
    @property
    def is_in_stock(self):
        if not self.track_inventory:
            return True
        return self.stock > 0
    
    @property
    def is_low_stock(self):
        return self.track_inventory and self.stock <= self.low_stock_threshold and self.stock > 0
    
    @property
    def average_rating(self):
        reviews = self.reviews.filter(is_approved=True)
        if reviews.exists():
            return round(reviews.aggregate(avg=models.Avg('rating'))['avg'], 1)
        return 0
    
    @property
    def reviews_count(self):
        return self.reviews.filter(is_approved=True).count()
    
    @property
    def has_variations(self):
        """Check if product has active variations (sizes/colors)."""
        return self.variations.filter(is_active=True).exists()
    
    def get_effective_price(self):
        """Get price considering variations."""
        if self.variations.exists():
            min_price = self.variations.filter(is_active=True).aggregate(
                min_price=models.Min('price')
            )['min_price']
            return min_price if min_price else self.price
        return self.price


class ProductImage(models.Model):
    """Additional product images."""
    
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='products/')
    alt_text = models.CharField(max_length=200, blank=True)
    order = models.PositiveIntegerField(default=0)
    
    class Meta:
        ordering = ['order']
    
    def __str__(self):
        return f"{self.product.name} - Image {self.order}"


class ProductVariation(models.Model):
    """Product variations for size, color, storage, and other attributes."""
    
    SIZE_CHOICES = [
        ('XS', 'Extra Small'),
        ('S', 'Small'),
        ('M', 'Medium'),
        ('L', 'Large'),
        ('XL', 'Extra Large'),
        ('XXL', '2X Large'),
        ('XXXL', '3X Large'),
        # Shoe sizes
        ('36', '36'), ('37', '37'), ('38', '38'), ('39', '39'), ('40', '40'),
        ('41', '41'), ('42', '42'), ('43', '43'), ('44', '44'), ('45', '45'),
        ('46', '46'), ('47', '47'), ('48', '48'),
    ]
    
    STORAGE_CHOICES = [
        ('32GB', '32GB'), ('64GB', '64GB'), ('128GB', '128GB'),
        ('256GB', '256GB'), ('512GB', '512GB'), ('1TB', '1TB'), ('2TB', '2TB'),
    ]
    
    RAM_CHOICES = [
        ('2GB', '2GB'), ('4GB', '4GB'), ('6GB', '6GB'), ('8GB', '8GB'),
        ('12GB', '12GB'), ('16GB', '16GB'), ('32GB', '32GB'), ('64GB', '64GB'),
    ]
    
    VOLUME_CHOICES = [
        ('30ml', '30ml'), ('50ml', '50ml'), ('75ml', '75ml'), ('100ml', '100ml'),
        ('150ml', '150ml'), ('200ml', '200ml'), ('250ml', '250ml'), ('500ml', '500ml'),
    ]
    
    MATERIAL_CHOICES = [
        ('cotton', 'Cotton'), ('polyester', 'Polyester'), ('leather', 'Leather'),
        ('synthetic', 'Synthetic'), ('wool', 'Wool'), ('silk', 'Silk'),
        ('denim', 'Denim'), ('suede', 'Suede'), ('canvas', 'Canvas'),
    ]
    
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='variations')
    
    # Core attributes
    size = models.CharField(max_length=10, blank=True)
    color = models.CharField(max_length=50, blank=True)
    color_code = models.CharField(max_length=7, blank=True, help_text="Hex color code e.g. #FF0000")
    
    # Electronics attributes
    storage = models.CharField(max_length=20, blank=True, help_text="Storage capacity e.g. 128GB")
    ram = models.CharField(max_length=20, blank=True, help_text="RAM size e.g. 8GB")
    
    # Beauty/Perfume attributes
    volume = models.CharField(max_length=20, blank=True, help_text="Volume e.g. 100ml")
    
    # Clothing/Accessories attributes
    material = models.CharField(max_length=50, blank=True, help_text="Material type")
    
    # Custom attributes for full flexibility (JSON)
    custom_attributes = models.JSONField(
        default=dict, 
        blank=True,
        help_text="Additional custom attributes as key-value pairs"
    )
    
    # Variation-specific pricing and stock
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True,
                                help_text="Leave blank to use product price")
    stock = models.PositiveIntegerField(default=0)
    sku_suffix = models.CharField(max_length=20, blank=True)
    
    image = models.ImageField(upload_to='products/variations/', blank=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['size', 'color', 'storage']
    
    def __str__(self):
        parts = [self.product.name]
        if self.size:
            parts.append(f"Size: {self.size}")
        if self.color:
            parts.append(f"Color: {self.color}")
        if self.storage:
            parts.append(f"Storage: {self.storage}")
        if self.ram:
            parts.append(f"RAM: {self.ram}")
        if self.volume:
            parts.append(f"Volume: {self.volume}")
        if self.material:
            parts.append(f"Material: {self.material}")
        return " - ".join(parts)
    
    def get_price(self):
        return self.price if self.price else self.product.price
    
    def get_sku(self):
        if self.sku_suffix:
            return f"{self.product.sku}-{self.sku_suffix}"
        return self.product.sku
    
    def get_display_name(self):
        """Get a display name for the variant."""
        attrs = []
        if self.size:
            attrs.append(self.size)
        if self.color:
            attrs.append(self.color)
        if self.storage:
            attrs.append(self.storage)
        if self.ram:
            attrs.append(f"{self.ram} RAM")
        if self.volume:
            attrs.append(self.volume)
        if self.material:
            attrs.append(self.material.title())
        return " / ".join(attrs) if attrs else "Default"
    
    @property
    def is_in_stock(self):
        return self.stock > 0


class Review(models.Model):
    """Product reviews and ratings."""
    
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='reviews')
    rating = models.PositiveIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    title = models.CharField(max_length=200, blank=True)
    comment = models.TextField()
    is_approved = models.BooleanField(default=False)
    is_verified_purchase = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Admin response fields
    admin_reply = models.TextField(blank=True, help_text="Admin response to the review")
    admin_reply_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        unique_together = ('product', 'user')
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.email} - {self.product.name} ({self.rating}/5)"


class Banner(models.Model):
    """Homepage and promotional banners."""
    
    POSITION_CHOICES = [
        ('hero', 'Hero Section'),
        ('promo', 'Promotional'),
        ('category', 'Category Banner'),
        ('sidebar', 'Sidebar'),
        ('shop_top', 'Shop Page Top Ads'),
    ]
    
    title = models.CharField(max_length=200)
    subtitle = models.CharField(max_length=300, blank=True)
    image = models.ImageField(upload_to='banners/')
    mobile_image = models.ImageField(upload_to='banners/mobile/', blank=True,
                                     help_text="Optional mobile-optimized image")
    link = models.URLField(blank=True)
    button_text = models.CharField(max_length=50, default="Shop Now")
    position = models.CharField(max_length=20, choices=POSITION_CHOICES, default='hero')
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    start_date = models.DateTimeField(null=True, blank=True)
    end_date = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['order', '-created_at']
    
    def __str__(self):
        return self.title


class Promotion(models.Model):
    """Flash sales, Friday deals, and other time-limited promotions."""
    
    PROMOTION_TYPES = [
        ('flash_sale', 'Flash Sale'),
        ('friday_deals', 'Friday Deals'),
        ('weekend_sale', 'Weekend Sale'),
        ('clearance', 'Clearance Sale'),
        ('seasonal', 'Seasonal Sale'),
        ('holiday', 'Holiday Special'),
    ]
    
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True)
    promotion_type = models.CharField(max_length=20, choices=PROMOTION_TYPES, default='flash_sale')
    description = models.TextField(blank=True)
    
    # Discount settings
    discount_percentage = models.PositiveIntegerField(default=10, 
        validators=[MinValueValidator(1), MaxValueValidator(90)],
        help_text="Discount percentage to apply")
    
    # Products
    products = models.ManyToManyField(Product, related_name='promotions', blank=True)
    categories = models.ManyToManyField(Category, related_name='promotions', blank=True,
        help_text="Apply to all products in these categories")
    
    # Display settings
    banner_image = models.ImageField(upload_to='promotions/', blank=True)
    banner_text = models.CharField(max_length=100, blank=True)
    background_color = models.CharField(max_length=7, default='#EF4444', help_text="Hex color code")
    text_color = models.CharField(max_length=7, default='#FFFFFF')
    
    # Timing
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()
    
    # Recurring (for Friday deals, etc.)
    is_recurring = models.BooleanField(default=False)
    recurring_days = models.CharField(max_length=50, blank=True, 
        help_text="Comma-separated days: 0=Mon, 4=Fri, 5=Sat, 6=Sun")
    
    # Status
    is_active = models.BooleanField(default=True)
    show_countdown = models.BooleanField(default=True)
    show_popup = models.BooleanField(default=False, help_text="Show as popup on homepage")
    popup_delay_seconds = models.PositiveIntegerField(default=3)
    
    # Priority for display ordering
    priority = models.PositiveIntegerField(default=0, help_text="Higher priority shows first")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-priority', '-created_at']
    
    def __str__(self):
        return f"{self.name} ({self.get_promotion_type_display()})"
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)
    
    @property
    def is_live(self):
        from django.utils import timezone
        now = timezone.now()
        if not self.is_active:
            return False
        if self.is_recurring:
            # Check if today is one of the recurring days
            today = now.weekday()
            if self.recurring_days:
                recurring = [int(d.strip()) for d in self.recurring_days.split(',')]
                if today not in recurring:
                    return False
        return self.start_date <= now <= self.end_date
    
    def get_products(self):
        """Get all products in this promotion."""
        from django.db.models import Q
        product_ids = list(self.products.values_list('id', flat=True))
        category_products = Product.objects.filter(
            category__in=self.categories.all(),
            is_active=True
        ).values_list('id', flat=True)
        product_ids.extend(category_products)
        return Product.objects.filter(id__in=product_ids, is_active=True).distinct()


class Advert(models.Model):
    """Site advertisements and banners."""
    
    POSITION_CHOICES = [
        ('homepage_top', 'Homepage Top'),
        ('homepage_middle', 'Homepage Middle'),
        ('homepage_bottom', 'Homepage Bottom'),
        ('sidebar', 'Sidebar'),
        ('product_page', 'Product Page'),
        ('category_page', 'Category Page'),
        ('cart_page', 'Cart Page'),
        ('popup', 'Popup'),
    ]
    
    SIZE_CHOICES = [
        ('small', 'Small (300x250)'),
        ('medium', 'Medium (728x90)'),
        ('large', 'Large (970x250)'),
        ('full', 'Full Width'),
        ('square', 'Square (300x300)'),
    ]
    
    name = models.CharField(max_length=200)
    position = models.CharField(max_length=20, choices=POSITION_CHOICES)
    size = models.CharField(max_length=20, choices=SIZE_CHOICES, default='medium')
    
    # Content
    image = models.ImageField(upload_to='adverts/')
    mobile_image = models.ImageField(upload_to='adverts/mobile/', blank=True)
    link = models.URLField(blank=True)
    alt_text = models.CharField(max_length=200, blank=True)
    
    # Popup settings
    show_once_per_session = models.BooleanField(default=True)
    popup_delay_seconds = models.PositiveIntegerField(default=5)
    
    # Timing
    start_date = models.DateTimeField(null=True, blank=True)
    end_date = models.DateTimeField(null=True, blank=True)
    
    # Display
    is_active = models.BooleanField(default=True)
    priority = models.PositiveIntegerField(default=0)
    
    # Tracking
    impressions = models.PositiveIntegerField(default=0)
    clicks = models.PositiveIntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-priority', '-created_at']
    
    def __str__(self):
        return f"{self.name} ({self.get_position_display()})"
    
    @property
    def is_live(self):
        from django.utils import timezone
        now = timezone.now()
        if not self.is_active:
            return False
        if self.start_date and now < self.start_date:
            return False
        if self.end_date and now > self.end_date:
            return False
        return True
    
    @property
    def ctr(self):
        """Click-through rate."""
        if self.impressions == 0:
            return 0
        return round((self.clicks / self.impressions) * 100, 2)


class Coupon(models.Model):
    """Discount coupons and promo codes."""
    
    DISCOUNT_TYPE_CHOICES = [
        ('percentage', 'Percentage'),
        ('fixed', 'Fixed Amount'),
    ]
    
    code = models.CharField(max_length=50, unique=True)
    description = models.CharField(max_length=300, blank=True)
    discount_type = models.CharField(max_length=15, choices=DISCOUNT_TYPE_CHOICES, default='percentage')
    discount_value = models.DecimalField(max_digits=10, decimal_places=2)
    minimum_order_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    maximum_discount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True,
                                           help_text="Max discount for percentage coupons")
    usage_limit = models.PositiveIntegerField(null=True, blank=True)
    usage_count = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    valid_from = models.DateTimeField()
    valid_until = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return self.code
    
    @property
    def is_valid(self):
        from django.utils import timezone
        now = timezone.now()
        if not self.is_active:
            return False
        if now < self.valid_from or now > self.valid_until:
            return False
        if self.usage_limit and self.usage_count >= self.usage_limit:
            return False
        return True
    
    def calculate_discount(self, order_total):
        if order_total < self.minimum_order_amount:
            return Decimal('0')
        
        if self.discount_type == 'percentage':
            discount = order_total * (self.discount_value / 100)
            if self.maximum_discount:
                discount = min(discount, self.maximum_discount)
        else:
            discount = self.discount_value
        
        return min(discount, order_total)


class SearchQuery(models.Model):
    """Track search queries for analytics and suggestions."""
    
    query = models.CharField(max_length=255, db_index=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='search_queries'
    )
    results_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = 'Search queries'
    
    def __str__(self):
        return f"{self.query} ({self.results_count} results)"
    
    @classmethod
    def get_trending_searches(cls, limit=10, days=7):
        """Get trending searches from the last N days."""
        from django.utils import timezone
        from datetime import timedelta
        from django.db.models import Count
        
        cutoff = timezone.now() - timedelta(days=days)
        return cls.objects.filter(
            created_at__gte=cutoff,
            results_count__gt=0
        ).values('query').annotate(
            search_count=Count('id')
        ).order_by('-search_count')[:limit]
    
    @classmethod
    def get_suggestions(cls, partial_query, limit=5):
        """Get search suggestions based on partial query."""
        if len(partial_query) < 2:
            return []
        return cls.objects.filter(
            query__istartswith=partial_query,
            results_count__gt=0
        ).values('query').annotate(
            search_count=Count('id')
        ).order_by('-search_count')[:limit]


class StockNotification(models.Model):
    """Notify users when product is back in stock."""
    
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='stock_notifications')
    email = models.EmailField()
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    variation = models.ForeignKey(
        'ProductVariation',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        help_text="Specific variation to notify about"
    )
    notified = models.BooleanField(default=False)
    notified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('product', 'email', 'variation')
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Notify {self.email} for {self.product.name}"


class ProductComparison(models.Model):
    """Store product comparisons for users."""
    
    session_key = models.CharField(max_length=40, db_index=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )
    products = models.ManyToManyField(Product, related_name='comparisons')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-updated_at']
    
    def __str__(self):
        return f"Comparison {self.id} - {self.products.count()} products"


class GiftCard(models.Model):
    """Digital gift cards."""
    
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('used', 'Used'),
        ('expired', 'Expired'),
        ('disabled', 'Disabled'),
    ]
    
    code = models.CharField(max_length=20, unique=True, db_index=True)
    initial_balance = models.DecimalField(max_digits=10, decimal_places=2)
    current_balance = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    
    # Purchaser info
    purchased_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='gift_cards_purchased'
    )
    recipient_email = models.EmailField(blank=True)
    recipient_name = models.CharField(max_length=100, blank=True)
    sender_name = models.CharField(max_length=100, blank=True)
    message = models.TextField(blank=True)
    
    # Usage
    redeemed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='gift_cards_redeemed'
    )
    
    # Dates
    valid_from = models.DateTimeField(auto_now_add=True)
    valid_until = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Gift Card {self.code} - GH₵{self.current_balance}"
    
    def save(self, *args, **kwargs):
        if not self.code:
            import secrets
            self.code = f"GC-{secrets.token_hex(6).upper()}"
        if self.current_balance is None:
            self.current_balance = self.initial_balance
        super().save(*args, **kwargs)
    
    @property
    def is_valid(self):
        from django.utils import timezone
        if self.status != 'active':
            return False
        if self.current_balance <= 0:
            return False
        if self.valid_until and timezone.now() > self.valid_until:
            return False
        return True
    
    def use_balance(self, amount):
        """Use a portion of the gift card balance."""
        if amount > self.current_balance:
            return False
        self.current_balance -= amount
        if self.current_balance == 0:
            self.status = 'used'
        self.save()
        return True


class GiftCardTransaction(models.Model):
    """Track gift card usage."""
    
    gift_card = models.ForeignKey(GiftCard, on_delete=models.CASCADE, related_name='transactions')
    order = models.ForeignKey('orders.Order', on_delete=models.SET_NULL, null=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    balance_after = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"GiftCard {self.gift_card.code} - GH₵{self.amount}"


class HomepageSection(models.Model):
    """
    Admin-manageable homepage sections for displaying curated product collections.
    Similar to Jumia's homepage sections: Best Deals, Black Friday, Electronics, etc.
    """
    
    SECTION_TYPES = [
        ('best_deals', 'Best Deals'),
        ('flash_sale', 'Flash Sale'),
        ('black_friday', 'Black Friday'),
        ('weekend_deals', 'Weekend Deals'),
        ('new_arrivals', 'New Arrivals'),
        ('trending', 'Trending Now'),
        ('best_sellers', 'Best Sellers'),
        ('clearance', 'Clearance Sale'),
        ('category_feature', 'Featured Category'),
        ('brand_spotlight', 'Brand Spotlight'),
        ('custom', 'Custom Section'),
    ]
    
    DISPLAY_STYLES = [
        ('grid', 'Product Grid'),
        ('carousel', 'Carousel/Slider'),
        ('banner_grid', 'Banner with Grid'),
        ('featured_large', 'Large Featured Items'),
    ]
    
    BACKGROUND_STYLES = [
        ('white', 'White'),
        ('gray', 'Light Gray'),
        ('gradient_amber', 'Amber Gradient'),
        ('gradient_dark', 'Dark Gradient'),
        ('gradient_red', 'Red/Orange Gradient (Deals)'),
        ('gradient_blue', 'Blue Gradient'),
        ('gradient_green', 'Green Gradient'),
        ('custom', 'Custom Color'),
    ]
    
    # Basic Info
    name = models.CharField(max_length=200, help_text='Section title displayed on homepage')
    slug = models.SlugField(max_length=200, unique=True)
    section_type = models.CharField(max_length=30, choices=SECTION_TYPES, default='custom')
    subtitle = models.CharField(max_length=300, blank=True, help_text='Optional subtitle/description')
    
    # Icon (for section header)
    icon_svg = models.TextField(blank=True, help_text='SVG code for section icon (optional)')
    icon_bg_color = models.CharField(max_length=50, default='bg-brand-amber', help_text='Tailwind bg class for icon')
    
    # Display Settings
    display_style = models.CharField(max_length=20, choices=DISPLAY_STYLES, default='grid')
    background_style = models.CharField(max_length=20, choices=BACKGROUND_STYLES, default='white')
    custom_bg_color = models.CharField(max_length=100, blank=True, help_text='CSS for custom background')
    
    # Products
    products = models.ManyToManyField(Product, blank=True, related_name='homepage_sections')
    categories = models.ManyToManyField(Category, blank=True, help_text='Auto-include products from these categories')
    brands = models.ManyToManyField(Brand, blank=True, help_text='Auto-include products from these brands')
    
    # Auto-populate options
    auto_populate = models.BooleanField(default=False, help_text='Auto-fill with products based on criteria')
    auto_criteria = models.CharField(max_length=50, blank=True, choices=[
        ('on_sale', 'Products on Sale'),
        ('trending', 'Trending Products'),
        ('featured', 'Featured Products'),
        ('new', 'Newest Products'),
        ('popular', 'Most Popular'),
        ('low_stock', 'Low Stock (Urgency)'),
    ])
    
    # Display Limits
    products_limit = models.PositiveIntegerField(default=12, help_text='Max products to show initially')
    show_view_all = models.BooleanField(default=True, help_text='Show "View All" button')
    view_all_link = models.CharField(max_length=200, blank=True, help_text='Custom link for View All button')
    
    # Promotional Banner (optional, shown beside products)
    banner_image = models.ImageField(upload_to='sections/banners/', blank=True)
    banner_mobile_image = models.ImageField(upload_to='sections/banners/mobile/', blank=True)
    banner_link = models.CharField(max_length=200, blank=True)
    banner_position = models.CharField(max_length=10, choices=[('left', 'Left'), ('right', 'Right'), ('top', 'Top')], default='left')
    
    # Countdown Timer (for flash sales, deals)
    show_countdown = models.BooleanField(default=False)
    countdown_end_date = models.DateTimeField(null=True, blank=True)
    
    # Scheduling
    is_active = models.BooleanField(default=True)
    start_date = models.DateTimeField(null=True, blank=True)
    end_date = models.DateTimeField(null=True, blank=True)
    
    # Ordering
    order = models.PositiveIntegerField(default=0, help_text='Lower numbers appear first')
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['order', 'created_at']
        verbose_name = 'Homepage Section'
        verbose_name_plural = 'Homepage Sections'
    
    def __str__(self):
        return f"{self.name} ({self.get_section_type_display()})"
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)
    
    @property
    def is_live(self):
        """Check if section should be displayed."""
        from django.utils import timezone
        if not self.is_active:
            return False
        now = timezone.now()
        if self.start_date and now < self.start_date:
            return False
        if self.end_date and now > self.end_date:
            return False
        return True
    
    def get_products(self):
        """Get all products for this section."""
        if self.auto_populate and self.auto_criteria:
            return self._get_auto_products()
        
        # Manual products + category/brand products
        product_ids = set(self.products.filter(is_active=True).values_list('id', flat=True))
        
        # Add products from selected categories
        if self.categories.exists():
            category_products = Product.objects.filter(
                is_active=True,
                category__in=self.categories.all()
            ).values_list('id', flat=True)
            product_ids.update(category_products)
        
        # Add products from selected brands
        if self.brands.exists():
            brand_products = Product.objects.filter(
                is_active=True,
                brand__in=self.brands.all()
            ).values_list('id', flat=True)
            product_ids.update(brand_products)
        
        return Product.objects.filter(
            id__in=product_ids,
            is_active=True
        ).select_related('category', 'brand')[:self.products_limit]
    
    def _get_auto_products(self):
        """Get products based on auto-populate criteria."""
        products = Product.objects.filter(is_active=True).select_related('category', 'brand')
        
        if self.auto_criteria == 'on_sale':
            products = products.filter(
                compare_at_price__isnull=False
            ).exclude(compare_at_price__lte=models.F('price'))
        elif self.auto_criteria == 'trending':
            products = products.filter(is_trending=True).order_by('-views_count')
        elif self.auto_criteria == 'featured':
            products = products.filter(is_featured=True)
        elif self.auto_criteria == 'new':
            products = products.order_by('-created_at')
        elif self.auto_criteria == 'popular':
            products = products.order_by('-views_count')
        elif self.auto_criteria == 'low_stock':
            products = products.filter(
                stock__gt=0,
                stock__lte=models.F('low_stock_threshold')
            )
        
        return products[:self.products_limit]
    
    def get_background_classes(self):
        """Get Tailwind classes for section background."""
        bg_classes = {
            'white': 'bg-white',
            'gray': 'bg-gray-50',
            'gradient_amber': 'bg-gradient-to-r from-brand-amber via-orange-500 to-red-500',
            'gradient_dark': 'bg-gradient-to-r from-brand-dark via-gray-900 to-brand-dark',
            'gradient_red': 'bg-gradient-to-r from-red-500 via-orange-500 to-brand-amber',
            'gradient_blue': 'bg-gradient-to-r from-blue-500 via-blue-600 to-indigo-600',
            'gradient_green': 'bg-gradient-to-r from-green-500 via-emerald-500 to-teal-500',
        }
        if self.background_style == 'custom':
            return self.custom_bg_color
        return bg_classes.get(self.background_style, 'bg-white')
    
    def get_text_classes(self):
        """Get text color classes based on background."""
        dark_bgs = ['gradient_amber', 'gradient_dark', 'gradient_red', 'gradient_blue', 'gradient_green']
        if self.background_style in dark_bgs:
            return 'text-white'
        return 'text-gray-900'


class SEOContent(models.Model):
    """
    Rich SEO content for various pages to improve search engine rankings.
    Displays keyword-rich content at bottom of pages.
    """
    
    PAGE_CHOICES = [
        ('home', 'Homepage'),
        ('shop', 'Shop Page'),
        ('category', 'Category Pages'),
        ('about', 'About Page'),
        ('contact', 'Contact Page'),
    ]
    
    page = models.CharField(max_length=20, choices=PAGE_CHOICES, unique=True)
    title = models.CharField(max_length=200, blank=True, help_text='Optional title for SEO section')
    content = models.TextField(help_text='Rich content with keywords for SEO')
    meta_keywords = models.TextField(blank=True, help_text='Comma-separated keywords')
    
    # Collapsible settings
    show_expanded = models.BooleanField(default=False, help_text='Show content expanded by default')
    max_height_collapsed = models.PositiveIntegerField(default=200, help_text='Max height in pixels when collapsed')
    
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'SEO Content'
        verbose_name_plural = 'SEO Contents'
    
    def __str__(self):
        return f"SEO Content - {self.get_page_display()}"


class DeliveryRegion(models.Model):
    """Top-level delivery regions (e.g., Greater Accra, Ashanti)."""
    name = models.CharField(max_length=100, unique=True)
    is_active = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order', 'name']

    def __str__(self):
        return self.name


class DeliveryZone(models.Model):
    """
    Delivery zones/cities within a region with specific costs and times.
    """
    region = models.ForeignKey(DeliveryRegion, on_delete=models.CASCADE, related_name='zones', null=True)
    name = models.CharField(max_length=100)
    
    # Standard delivery
    standard_min_days = models.PositiveIntegerField(default=3)
    standard_max_days = models.PositiveIntegerField(default=7)
    standard_cost = models.DecimalField(max_digits=10, decimal_places=2, default=20.00)
    
    # Express delivery
    express_available = models.BooleanField(default=True)
    express_min_days = models.PositiveIntegerField(default=1)
    express_max_days = models.PositiveIntegerField(default=2)
    express_cost = models.DecimalField(max_digits=10, decimal_places=2, default=50.00)
    
    # Free delivery settings
    free_delivery_enabled = models.BooleanField(default=False, help_text="Enable free delivery for this zone when minimum order is met")
    free_delivery_min_amount = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        null=True, 
        blank=True,
        help_text="Minimum cart amount to qualify for free delivery"
    )
    
    # Pickup stations
    has_pickup_stations = models.BooleanField(default=False)
    pickup_station_count = models.PositiveIntegerField(default=0)
    
    is_active = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)
    
    class Meta:
        ordering = ['region', 'order', 'name']
    
    def __str__(self):
        return f"{self.region.name} - {self.name}" if self.region else self.name
    
    def get_delivery_estimate(self):
        """Get formatted delivery estimate string."""
        if self.standard_min_days == self.standard_max_days:
            return f"{self.standard_min_days} day{'s' if self.standard_min_days > 1 else ''}"
        return f"{self.standard_min_days}-{self.standard_max_days} days"
    
    def get_free_delivery_info(self):
        """Get free delivery info dict."""
        if self.free_delivery_enabled and self.free_delivery_min_amount:
            return {
                'enabled': True,
                'min_amount': self.free_delivery_min_amount,
                'message': f'Free delivery on orders above GH₵{self.free_delivery_min_amount}'
            }
        return {'enabled': False}


class DeliveryCategory(models.Model):
    """
    Product delivery categories for zone-based pricing.
    Allows different delivery costs for small, medium, and large items.
    """
    CATEGORY_TYPES = [
        ('small', 'Small'),
        ('medium', 'Medium'),
        ('large', 'Large'),
    ]
    
    category_type = models.CharField(max_length=10, choices=CATEGORY_TYPES, unique=True)
    name = models.CharField(max_length=100)  # e.g., "Small (shoes, dresses, phones)"
    description = models.TextField(blank=True, help_text="Examples of products in this category")
    
    class Meta:
        verbose_name_plural = 'Delivery Categories'
        ordering = ['category_type']
    
    def __str__(self):
        return self.name


class ZoneDeliveryPrice(models.Model):
    """
    Pricing matrix for delivery zones based on product category.
    Example: Zone 1 + Small = ₵15, Zone 1 + Medium = ₵30, Zone 1 + Large = ₵80
    """
    zone = models.ForeignKey(DeliveryZone, on_delete=models.CASCADE, related_name='category_prices')
    category = models.ForeignKey(DeliveryCategory, on_delete=models.CASCADE, related_name='zone_prices')
    
    # Pricing
    standard_cost = models.DecimalField(
        max_digits=10, 
        decimal_places=2,
        help_text="Standard delivery cost for this zone + category combination"
    )
    express_cost = models.DecimalField(
        max_digits=10, 
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Express delivery cost (optional, if different from zone default)"
    )
    
    # Delivery times (can override zone defaults)
    standard_min_days = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Min days for standard delivery (leave blank to use zone default)"
    )
    standard_max_days = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Max days for standard delivery (leave blank to use zone default)"
    )
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['zone', 'category']
        verbose_name_plural = 'Zone Delivery Prices'
        ordering = ['zone', 'category']
    
    def __str__(self):
        return f"{self.zone.name} - {self.category.name}: ₵{self.standard_cost}"
    
    def get_effective_standard_cost(self):
        """Get the standard cost (always required)."""
        return self.standard_cost
    
    def get_effective_express_cost(self):
        """Get express cost or fallback to zone's express cost."""
        return self.express_cost if self.express_cost else self.zone.express_cost
    
    def get_delivery_estimate(self, express=False):
        """Get delivery estimate for this zone-category combo."""
        if express:
            min_days = self.zone.express_min_days
            max_days = self.zone.express_max_days
        else:
            min_days = self.standard_min_days or self.zone.standard_min_days
            max_days = self.standard_max_days or self.zone.standard_max_days
        
        if min_days == max_days:
            return f"{min_days} day{'s' if min_days > 1 else ''}"
        return f"{min_days}-{max_days} days"