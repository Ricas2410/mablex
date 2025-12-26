from django.db import models
from django.conf import settings
from django.core.cache import cache


class HeroImage(models.Model):
    """
    Multiple hero images for the site's hero section.
    Allows for carousel/slider functionality.
    """
    site_settings = models.ForeignKey(
        'SiteSettings',
        on_delete=models.CASCADE,
        related_name='hero_images'
    )
    image = models.ImageField(upload_to='site/hero/')
    title = models.CharField(max_length=200, blank=True, help_text='Optional title for the image')
    subtitle = models.CharField(max_length=300, blank=True, help_text='Optional subtitle for the image')
    button_text = models.CharField(max_length=50, default='Shop Now', blank=True)
    button_link = models.CharField(max_length=200, default='/shop/', blank=True)
    is_active = models.BooleanField(default=True)
    order = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['order', 'created_at']
        verbose_name_plural = 'Hero Images'
    
    def __str__(self):
        return f"Hero Image {self.id} - {self.title or 'Untitled'}"


class SiteSettings(models.Model):
    """
    Singleton model for site-wide settings.
    Only one instance should exist.
    """
    # Basic Info
    site_name = models.CharField(max_length=100, default='Mablex Store')
    site_tagline = models.CharField(max_length=200, default='Discover Quality. Shop Smart.')
    site_description = models.TextField(
        default='Discover premium perfumes, beauty essentials, fashion, and lifestyle products at Mablex Store. Ghana\'s trusted destination for quality and style with fast delivery.',
        help_text='Used for SEO meta description (Recommended: 120-160 characters)'
    )
    site_keywords = models.TextField(
        default='online shopping ghana, Mablex Store, designer perfumes, beauty products, high-quality fashion, lifestyle essentials, fast delivery ghana',
        help_text='Comma-separated search keywords'
    )
    logo = models.ImageField(upload_to='site/', blank=True, null=True)
    favicon = models.ImageField(upload_to='site/', blank=True, null=True)
    
    # Contact Information
    contact_email = models.EmailField(default='info@mablex.store')
    contact_phone = models.CharField(max_length=20, default='+233 XX XXX XXXX')
    contact_phone_2 = models.CharField(max_length=20, blank=True, default='')
    whatsapp_number = models.CharField(max_length=20, default='+233XXXXXXXXX', help_text='Without + or spaces, e.g., 233XXXXXXXXX')
    address = models.TextField(default='Accra, Ghana')
    google_maps_embed = models.TextField(blank=True, help_text='Google Maps embed iframe code')
    
    # Business Hours
    business_hours = models.TextField(
        default='Monday - Friday: 9:00 AM - 6:00 PM\nSaturday: 10:00 AM - 4:00 PM\nSunday: Closed',
        help_text='Business hours, one per line'
    )
    
    # Social Media Links
    facebook_url = models.URLField(blank=True, default='')
    instagram_url = models.URLField(blank=True, default='')
    twitter_url = models.URLField(blank=True, default='')
    tiktok_url = models.URLField(blank=True, default='')
    youtube_url = models.URLField(blank=True, default='')
    linkedin_url = models.URLField(blank=True, default='')
    
    # Hero Section (Fallback when no banners exist)
    hero_title = models.CharField(max_length=200, default='Discover Quality. Shop Smart.')
    hero_subtitle = models.TextField(default='Explore premium perfumes, beauty essentials, fashionwear, and more — all delivered with speed and care.')
    hero_button_text = models.CharField(max_length=50, default='Shop Now')
    hero_button_link = models.CharField(max_length=200, default='/shop/')
    hero_image = models.ImageField(upload_to='site/hero/', blank=True, null=True)
    
    # Announcement Bar
    announcement_enabled = models.BooleanField(default=True)
    announcement_text = models.CharField(max_length=200, default='Free Delivery on orders over GH₵100 | Fast & Secure Checkout')
    announcement_link = models.CharField(max_length=200, blank=True, default='')
    announcement_bg_color = models.CharField(max_length=7, default='#1a1a1a', help_text='Hex color code')
    
    # Shipping Settings
    default_shipping_cost = models.DecimalField(max_digits=10, decimal_places=2, default=20.00)
    free_shipping_threshold = models.DecimalField(max_digits=10, decimal_places=2, default=100.00)
    express_shipping_cost = models.DecimalField(max_digits=10, decimal_places=2, default=50.00)
    
    # Order Settings
    min_order_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    low_stock_threshold = models.PositiveIntegerField(default=5)
    
    # Email Notifications
    order_notification_email = models.EmailField(blank=True, default='', help_text='Email to receive order notifications')
    send_order_confirmation = models.BooleanField(default=True)
    send_shipping_updates = models.BooleanField(default=True)
    
    # Footer Content
    footer_about = models.TextField(
        default='Mablex Store is your trusted destination for premium perfumes, beauty products, and fashion in Ghana. Quality products, fast delivery, and exceptional service.',
        help_text='Short about text for footer'
    )
    footer_copyright = models.CharField(max_length=200, default='© 2024 Mablex Store. All rights reserved.')

    # Editable Content Pages
    shipping_policy = models.TextField(
        default="""<h2 class="text-xl font-semibold text-brand-dark mt-8 mb-4">Delivery Areas</h2>
<p class="text-gray-600 mb-4">
    We currently deliver to all regions in Ghana. Delivery times may vary based on your location.
</p>

<div class="bg-brand-gray rounded-xl p-6 my-6">
    <h3 class="font-semibold text-brand-dark mb-4">Delivery Timeframes</h3>
    <ul class="space-y-3">
        <li class="flex justify-between items-center border-b border-gray-200 pb-3">
            <span class="text-gray-700">Greater Accra Region</span>
            <span class="font-medium text-brand-dark">1-2 Business Days</span>
        </li>
        <li class="flex justify-between items-center border-b border-gray-200 pb-3">
            <span class="text-gray-700">Ashanti Region</span>
            <span class="font-medium text-brand-dark">2-3 Business Days</span>
        </li>
        <li class="flex justify-between items-center border-b border-gray-200 pb-3">
            <span class="text-gray-700">Other Regions</span>
            <span class="font-medium text-brand-dark">3-5 Business Days</span>
        </li>
        <li class="flex justify-between items-center">
            <span class="text-gray-700">Remote Areas</span>
            <span class="font-medium text-brand-dark">5-7 Business Days</span>
        </li>
    </ul>
</div>

<h2 class="text-xl font-semibold text-brand-dark mt-8 mb-4">Shipping Rates</h2>
<div class="bg-green-50 border border-green-200 rounded-xl p-6 mb-6">
    <div class="flex items-center gap-3">
        <svg class="w-8 h-8 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"/>
        </svg>
        <div>
            <p class="font-semibold text-green-800">Free Delivery on Orders Over GH₵100</p>
            <p class="text-sm text-green-600">Applicable to all regions in Ghana</p>
        </div>
    </div>
</div>

<table class="w-full border-collapse border border-gray-200 rounded-lg overflow-hidden">
    <thead class="bg-brand-gray">
        <tr>
            <th class="text-left px-4 py-3 font-semibold text-gray-700">Order Value</th>
            <th class="text-left px-4 py-3 font-semibold text-gray-700">Shipping Fee</th>
        </tr>
    </thead>
    <tbody>
        <tr class="border-t border-gray-200">
            <td class="px-4 py-3 text-gray-600">Under GH₵50</td>
            <td class="px-4 py-3 text-gray-900 font-medium">GH₵15</td>
        </tr>
        <tr class="border-t border-gray-200">
            <td class="px-4 py-3 text-gray-600">GH₵50 - GH₵99</td>
            <td class="px-4 py-3 text-gray-900 font-medium">GH₵10</td>
        </tr>
        <tr class="border-t border-gray-200">
            <td class="px-4 py-3 text-gray-600">GH₵100 and above</td>
            <td class="px-4 py-3 text-green-600 font-medium">FREE</td>
        </tr>
    </tbody>
</table>

<h2 class="text-xl font-semibold text-brand-dark mt-8 mb-4">Order Tracking</h2>
<p class="text-gray-600 mb-4">
    Once your order is shipped, you will receive an SMS and email with tracking information. You can also track your order using your order number on our <a href="/orders/tracking/" class="text-brand-amber hover:underline">Order Tracking</a> page.
</p>

<h2 class="text-xl font-semibold text-brand-dark mt-8 mb-4">Important Notes</h2>
<ul class="list-disc list-inside text-gray-600 space-y-2">
    <li>Delivery times are estimates and may vary due to unforeseen circumstances</li>
    <li>Orders placed after 4:00 PM will be processed the next business day</li>
    <li>Weekend and holiday orders will be processed on the next business day</li>
    <li>Please ensure your delivery address and phone number are correct</li>
    <li>Someone must be available to receive the package at the delivery address</li>
</ul>

<h2 class="text-xl font-semibold text-brand-dark mt-8 mb-4">Contact Us</h2>
<p class="text-gray-600">
    If you have any questions about shipping, please <a href="/contact/" class="text-brand-amber hover:underline">contact us</a> or call our customer service line.
</p>""",
        help_text='HTML content for the shipping policy page'
    )
    returns_policy = models.TextField(
        default="""<!-- Return Policy Overview -->
<div class="bg-brand-amber/10 border border-brand-amber/30 rounded-xl p-6 mb-8">
    <div class="flex items-start gap-4">
        <svg class="w-8 h-8 text-brand-amber flex-shrink-0 mt-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"/>
        </svg>
        <div>
            <h3 class="font-semibold text-brand-dark text-lg mb-2">7-Day Return Policy</h3>
            <p class="text-gray-600">We offer a 7-day return policy on most items. If you're not satisfied with your purchase, you can return it within 7 days of delivery for a full refund or exchange.</p>
        </div>
    </div>
</div>

<h2 class="text-xl font-semibold text-brand-dark mt-8 mb-4">Eligibility for Returns</h2>
<p class="text-gray-600 mb-4">To be eligible for a return, the following conditions must be met:</p>
<ul class="list-disc list-inside text-gray-600 space-y-2 mb-6">
    <li>Item must be returned within 7 days of delivery</li>
    <li>Item must be unused and in its original condition</li>
    <li>Item must be in original packaging with all tags attached</li>
    <li>Proof of purchase (receipt or order confirmation) is required</li>
</ul>

<h2 class="text-xl font-semibold text-brand-dark mt-8 mb-4">Non-Returnable Items</h2>
<div class="bg-red-50 border border-red-200 rounded-xl p-6 mb-6">
    <p class="text-red-800 font-medium mb-3">The following items cannot be returned:</p>
    <ul class="list-disc list-inside text-red-700 space-y-2">
        <li>Perfumes and fragrances (once opened)</li>
        <li>Body creams and lotions (once opened)</li>
        <li>Underwear and intimate apparel</li>
        <li>Items marked as "Final Sale" or "Non-Returnable"</li>
        <li>Customized or personalized items</li>
    </ul>
</div>

<h2 class="text-xl font-semibold text-brand-dark mt-8 mb-4">How to Return an Item</h2>
<div class="space-y-4">
    <div class="flex gap-4 items-start">
        <div class="w-10 h-10 bg-brand-amber rounded-full flex items-center justify-center flex-shrink-0">
            <span class="text-white font-bold">1</span>
        </div>
        <div>
            <h3 class="font-semibold text-gray-900">Contact Us</h3>
            <p class="text-gray-600">Email us at <a href="mailto:info@mablex.store" class="text-brand-amber font-semibold hover:underline">info@mablex.store</a> or call our customer service with your order number and reason for return.</p>
        </div>
    </div>
    <div class="flex gap-4 items-start">
        <div class="w-10 h-10 bg-brand-amber rounded-full flex items-center justify-center flex-shrink-0">
            <span class="text-white font-bold">2</span>
        </div>
        <div>
            <h3 class="font-semibold text-gray-900">Get Return Authorization</h3>
            <p class="text-gray-600">Once approved, you'll receive a Return Authorization Number and instructions on how to send the item back.</p>
        </div>
    </div>
    <div class="flex gap-4 items-start">
        <div class="w-10 h-10 bg-brand-amber rounded-full flex items-center justify-center flex-shrink-0">
            <span class="text-white font-bold">3</span>
        </div>
        <div>
            <h3 class="font-semibold text-gray-900">Ship the Item</h3>
            <p class="text-gray-600">Pack the item securely and ship it to our return address. Include the Return Authorization Number in the package.</p>
        </div>
    </div>
    <div class="flex gap-4 items-start">
        <div class="w-10 h-10 bg-brand-amber rounded-full flex items-center justify-center flex-shrink-0">
            <span class="text-white font-bold">4</span>
        </div>
        <div>
            <h3 class="font-semibold text-gray-900">Receive Your Refund</h3>
            <p class="text-gray-600">Once we receive and inspect the item, we'll process your refund within 5-7 business days.</p>
        </div>
    </div>
</div>

<h2 class="text-xl font-semibold text-brand-dark mt-8 mb-4">Refund Methods</h2>
<table class="w-full border-collapse border border-gray-200 rounded-lg overflow-hidden mb-6">
    <thead class="bg-brand-gray">
        <tr>
            <th class="text-left px-4 py-3 font-semibold text-gray-700">Original Payment</th>
            <th class="text-left px-4 py-3 font-semibold text-gray-700">Refund Method</th>
            <th class="text-left px-4 py-3 font-semibold text-gray-700">Processing Time</th>
        </tr>
    </thead>
    <tbody>
        <tr class="border-t border-gray-200">
            <td class="px-4 py-3 text-gray-600">Mobile Money</td>
            <td class="px-4 py-3 text-gray-900">Same Mobile Money number</td>
            <td class="px-4 py-3 text-gray-600">3-5 business days</td>
        </tr>
        <tr class="border-t border-gray-200">
            <td class="px-4 py-3 text-gray-600">Card Payment</td>
            <td class="px-4 py-3 text-gray-900">Original card used</td>
            <td class="px-4 py-3 text-gray-600">5-7 business days</td>
        </tr>
        <tr class="border-t border-gray-200">
            <td class="px-4 py-3 text-gray-600">Bank Transfer</td>
            <td class="px-4 py-3 text-gray-900">Bank account</td>
            <td class="px-4 py-3 text-gray-600">5-10 business days</td>
        </tr>
    </tbody>
</table>

<h2 class="text-xl font-semibold text-brand-dark mt-8 mb-4">Exchanges</h2>
<p class="text-gray-600 mb-4">
    If you wish to exchange an item for a different size or color, please follow the return process and place a new order for the desired item. This ensures the fastest processing time.
</p>

<h2 class="text-xl font-semibold text-brand-dark mt-8 mb-4">Damaged or Defective Items</h2>
<p class="text-gray-600 mb-4">
    If you receive a damaged or defective item, please contact us immediately with photos of the damage. We will arrange for a free return pickup and send you a replacement at no additional cost.
</p>

<div class="bg-brand-gray rounded-xl p-6 mt-8">
    <h3 class="font-semibold text-brand-dark mb-3">Need Help?</h3>
    <p class="text-gray-600 mb-4">Our customer service team is here to help with any return or refund questions.</p>
    <a href="/contact/" class="inline-flex items-center gap-2 bg-brand-amber text-white px-6 py-3 rounded-lg font-medium hover:bg-amber-600 transition">
        <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"/>
        </svg>
        Contact Us
    </a>
</div>""",
        help_text='HTML content for the returns and refunds policy page'
    )
    terms_conditions = models.TextField(
        default="""<div class="bg-brand-amber/10 border border-brand-amber/30 rounded-xl p-6 mb-8">
    <p class="text-gray-700 m-0">By using Mablex Store, you agree to these terms. Please read them carefully before making a purchase.</p>
</div>

<h2 class="text-xl font-bold text-brand-dark mt-8 mb-4">1. Acceptance of Terms</h2>
<p class="text-gray-600">Welcome to Mablex Store ("we," "our," or "us"). By accessing or using our website at mablex.store (the "Site"), you agree to be bound by these Terms and Conditions. If you do not agree to these terms, please do not use our services.</p>
<p class="text-gray-600">We reserve the right to update these terms at any time. Changes will be effective immediately upon posting. Your continued use of the Site constitutes acceptance of the revised terms.</p>

<h2 class="text-xl font-bold text-brand-dark mt-8 mb-4">2. Eligibility</h2>
<p class="text-gray-600">You must be at least 18 years old to make purchases on our Site. By using our services, you represent and warrant that you have the legal capacity to enter into binding contracts.</p>

<h2 class="text-xl font-bold text-brand-dark mt-8 mb-4">3. Account Registration</h2>
<p class="text-gray-600">To access certain features, you may need to create an account. You are responsible for:</p>
<ul class="text-gray-600 list-disc list-inside space-y-2">
    <li>Providing accurate and complete registration information</li>
    <li>Maintaining the confidentiality of your account credentials</li>
    <li>All activities that occur under your account</li>
    <li>Notifying us immediately of any unauthorized use</li>
</ul>

<h2 class="text-xl font-bold text-brand-dark mt-8 mb-4">4. Products and Pricing</h2>
<p class="text-gray-600">All products are subject to availability. We strive to display accurate product information, including descriptions, images, and pricing. However:</p>
<ul class="text-gray-600 list-disc list-inside space-y-2">
    <li>Prices are displayed in Ghanaian Cedis (GH₵) and may change without notice</li>
    <li>Product images are for illustration purposes and may differ from actual products</li>
    <li>We reserve the right to limit order quantities</li>
    <li>We may discontinue any product at any time</li>
</ul>

<h2 class="text-xl font-bold text-brand-dark mt-8 mb-4">5. Orders and Payment</h2>
<p class="text-gray-600">When you place an order:</p>
<ul class="text-gray-600 list-disc list-inside space-y-2">
    <li>You offer to purchase products at the prices displayed</li>
    <li>We may accept or decline your order at our discretion</li>
    <li>Payment must be completed before order processing</li>
    <li>We accept payments via Paystack (cards and Mobile Money)</li>
</ul>
<p class="text-gray-600 mt-4">All payments are processed securely through Paystack. We do not store your payment card details.</p>

<h2 class="text-xl font-bold text-brand-dark mt-8 mb-4">6. Shipping and Delivery</h2>
<p class="text-gray-600">We deliver to all regions in Ghana. Delivery timeframes are estimates and may vary. Please refer to our <a href="/shipping/" class="text-brand-amber hover:underline">Shipping Policy</a> for detailed information.</p>

<h2 class="text-xl font-bold text-brand-dark mt-8 mb-4">7. Returns and Refunds</h2>
<p class="text-gray-600">We offer a 7-day return policy on eligible items. Please refer to our <a href="/returns/" class="text-brand-amber hover:underline">Returns & Refunds Policy</a> for conditions and procedures.</p>

<h2 class="text-xl font-bold text-brand-dark mt-8 mb-4">8. Intellectual Property</h2>
<p class="text-gray-600">All content on this Site, including text, graphics, logos, images, and software, is the property of Mablex Store and is protected by intellectual property laws. You may not reproduce, distribute, or create derivative works without our written permission.</p>

<h2 class="text-xl font-bold text-brand-dark mt-8 mb-4">9. Prohibited Conduct</h2>
<p class="text-gray-600">You agree not to:</p>
<ul class="text-gray-600 list-disc list-inside space-y-2">
    <li>Use the Site for any unlawful purpose</li>
    <li>Attempt to gain unauthorized access to our systems</li>
    <li>Interfere with the proper functioning of the Site</li>
    <li>Submit false or misleading information</li>
    <li>Engage in fraudulent activities</li>
</ul>

<h2 class="text-xl font-bold text-brand-dark mt-8 mb-4">10. Limitation of Liability</h2>
<p class="text-gray-600">To the maximum extent permitted by law, Mablex Store shall not be liable for any indirect, incidental, special, or consequential damages arising from your use of our services.</p>

<h2 class="text-xl font-bold text-brand-dark mt-8 mb-4">11. Governing Law</h2>
<p class="text-gray-600">These Terms are governed by the laws of the Republic of Ghana. Any disputes shall be resolved in the courts of Ghana.</p>

<h2 class="text-xl font-bold text-brand-dark mt-8 mb-4">12. Contact Information</h2>
<div class="bg-gray-50 rounded-xl p-6 mt-4">
    <p class="text-gray-600 mb-2">For questions about these Terms & Conditions:</p>
    <ul class="text-gray-600 space-y-1">
        <li><strong>Email:</strong> info@mablex.store</li>
        <li><strong>Phone:</strong> +233 XX XXX XXXX</li>
        <li><strong>Address:</strong> Accra, Ghana</li>
    </ul>
</div>""",
        help_text='HTML content for the terms and conditions page'
    )
    
    # Analytics & Tracking
    google_analytics_id = models.CharField(max_length=50, blank=True, default='', help_text='e.g., G-XXXXXXXXXX')
    facebook_pixel_id = models.CharField(max_length=50, blank=True, default='')
    
    # SEO
    canonical_domain = models.CharField(max_length=100, default='https://mablex.store')
    robots_index = models.BooleanField(default=True, help_text='Allow search engines to index this site')
    
    # Maintenance Mode
    maintenance_mode = models.BooleanField(default=False)
    maintenance_message = models.TextField(default='We are currently performing scheduled maintenance. Please check back soon!')
    
    # PWA Settings
    pwa_enabled = models.BooleanField(default=True, help_text='Enable Progressive Web App features')
    pwa_name = models.CharField(max_length=100, default='Mablex Store', help_text='Full app name for PWA')
    pwa_short_name = models.CharField(max_length=20, default='Mablex', help_text='Short name for home screen')
    pwa_theme_color = models.CharField(max_length=7, default='#F59E0B', help_text='Theme color (hex)')
    pwa_background_color = models.CharField(max_length=7, default='#FFFFFF', help_text='Splash screen background (hex)')
    pwa_icon_192 = models.ImageField(upload_to='pwa/', blank=True, null=True, help_text='192x192 PNG icon for PWA')
    pwa_icon_512 = models.ImageField(upload_to='pwa/', blank=True, null=True, help_text='512x512 PNG icon for PWA')
    
    # Timestamps
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Site Settings'
        verbose_name_plural = 'Site Settings'
    
    def __str__(self):
        return 'Site Settings'
    
    def save(self, *args, **kwargs):
        # Ensure only one instance exists
        self.pk = 1
        super().save(*args, **kwargs)
        # Clear cache when settings are updated
        cache.delete('site_settings')
    
    @classmethod
    def get_settings(cls):
        """Get cached settings or create default instance."""
        settings = cache.get('site_settings')
        if settings is None:
            settings, created = cls.objects.get_or_create(pk=1)
            cache.set('site_settings', settings, 3600)  # Cache for 1 hour
        return settings
    

class PageView(models.Model):
    """
    Track page views for analytics.
    """
    path = models.CharField(max_length=500, db_index=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    session_key = models.CharField(max_length=40, db_index=True, null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(null=True, blank=True)
    referrer = models.TextField(null=True, blank=True)
    
    # Reference to product if viewed
    product = models.ForeignKey('shop.Product', on_delete=models.SET_NULL, null=True, blank=True, related_name='page_views')
    
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)
    
    class Meta:
        ordering = ['-timestamp']
        verbose_name = 'Page View'
        verbose_name_plural = 'Page Views'
    
    def __str__(self):
        return f"View of {self.path} at {self.timestamp}"

    @classmethod
    def get_realtime_visitors(cls, minutes=15):
        """Get count of active users in the last N minutes."""
        from django.utils import timezone
        from datetime import timedelta
        cutoff = timezone.now() - timedelta(minutes=minutes)
        return cls.objects.filter(timestamp__gte=cutoff).values('session_key', 'ip_address').distinct().count()

    @classmethod
    def get_popular_products(cls, days=30, limit=10):
        """Get most viewed products."""
        from django.utils import timezone
        from datetime import timedelta
        cutoff = timezone.now() - timedelta(days=days)
        return cls.objects.filter(
            timestamp__gte=cutoff,
            product__isnull=False
        ).values('product__name', 'product__id', 'product__slug').annotate(
            view_count=models.Count('id')
        ).order_by('-view_count')[:limit]
