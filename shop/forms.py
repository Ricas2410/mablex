from django import forms
from .models import Product, Category, Review, Coupon, Banner


class ProductForm(forms.ModelForm):
    """Form for creating and updating products."""
    class Meta:
        model = Product
        fields = [
            'name', 'sku', 'category', 'brand', 'description', 'short_description',
            'price', 'compare_at_price', 'stock', 'image', 'gender',
            'is_active', 'is_featured', 'is_trending',
            'scent_notes', 'volume_ml', 'skin_type', 'ingredients',
            'material', 'sizes_available', 'colors_available',
            'meta_title', 'meta_description'
        ]
        widgets = {
            'description': forms.Textarea(attrs={'rows': 5}),
            'short_description': forms.TextInput(),
            'scent_notes': forms.TextInput(attrs={'placeholder': 'e.g., Citrus, Woody, Floral'}),
            'sizes_available': forms.TextInput(attrs={'placeholder': 'e.g., S, M, L, XL'}),
            'colors_available': forms.TextInput(attrs={'placeholder': 'e.g., Black, White, Blue'}),
        }


class CategoryForm(forms.ModelForm):
    """Form for creating and updating categories."""
    class Meta:
        model = Category
        fields = ['name', 'category_type', 'parent', 'description', 'image', 'order', 'is_active']


class ReviewForm(forms.ModelForm):
    """Form for submitting product reviews."""
    class Meta:
        model = Review
        fields = ['rating', 'title', 'comment']
        widgets = {
            'rating': forms.Select(choices=[(i, f'{i} Star{"s" if i > 1 else ""}') for i in range(1, 6)]),
            'title': forms.TextInput(attrs={
                'class': 'w-full border border-gray-300 rounded-lg px-4 py-2',
                'placeholder': 'Review title'
            }),
            'comment': forms.Textarea(attrs={
                'class': 'w-full border border-gray-300 rounded-lg px-4 py-2',
                'rows': 4,
                'placeholder': 'Write your review...'
            }),
        }


class CouponForm(forms.ModelForm):
    """Form for creating and updating coupons."""
    class Meta:
        model = Coupon
        fields = ['code', 'discount_type', 'discount_value', 'minimum_order_amount',
                  'usage_limit', 'valid_from', 'valid_until', 'is_active']
        widgets = {
            'valid_from': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'valid_until': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'code': forms.TextInput(attrs={'class': 'uppercase'}),
        }


class BannerForm(forms.ModelForm):
    """Form for creating and updating banners."""
    class Meta:
        model = Banner
        fields = ['title', 'subtitle', 'button_text', 'link', 'image', 'order', 'is_active']


class ContactForm(forms.Form):
    """Contact form for customer inquiries."""
    name = forms.CharField(max_length=100, widget=forms.TextInput(attrs={
        'class': 'w-full border border-gray-300 rounded-lg px-4 py-3 focus:ring-2 focus:ring-brand-amber focus:outline-none',
        'placeholder': 'Your Name'
    }))
    email = forms.EmailField(widget=forms.EmailInput(attrs={
        'class': 'w-full border border-gray-300 rounded-lg px-4 py-3 focus:ring-2 focus:ring-brand-amber focus:outline-none',
        'placeholder': 'Your Email'
    }))
    subject = forms.CharField(max_length=200, widget=forms.TextInput(attrs={
        'class': 'w-full border border-gray-300 rounded-lg px-4 py-3 focus:ring-2 focus:ring-brand-amber focus:outline-none',
        'placeholder': 'Subject'
    }))
    message = forms.CharField(widget=forms.Textarea(attrs={
        'class': 'w-full border border-gray-300 rounded-lg px-4 py-3 focus:ring-2 focus:ring-brand-amber focus:outline-none',
        'rows': 5,
        'placeholder': 'Your Message'
    }))


class NewsletterForm(forms.Form):
    """Newsletter subscription form."""
    email = forms.EmailField(widget=forms.EmailInput(attrs={
        'class': 'flex-1 px-4 py-3 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-amber',
        'placeholder': 'Enter your email'
    }))
