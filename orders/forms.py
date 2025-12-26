from django import forms
from .models import Order


class CheckoutForm(forms.Form):
    """Checkout form for collecting customer and shipping information."""
    
    REGION_CHOICES = [
        ('', 'Select Region'),
        ('Greater Accra', 'Greater Accra'),
        ('Ashanti', 'Ashanti'),
        ('Western', 'Western'),
        ('Central', 'Central'),
        ('Eastern', 'Eastern'),
        ('Northern', 'Northern'),
        ('Volta', 'Volta'),
        ('Upper East', 'Upper East'),
        ('Upper West', 'Upper West'),
        ('Bono', 'Bono'),
        ('Bono East', 'Bono East'),
        ('Ahafo', 'Ahafo'),
        ('Savannah', 'Savannah'),
        ('North East', 'North East'),
        ('Oti', 'Oti'),
        ('Western North', 'Western North'),
    ]
    
    PAYMENT_CHOICES = [
        ('paystack_card', 'Card Payment'),
        ('paystack_momo', 'Mobile Money'),
    ]
    
    # Contact Information
    first_name = forms.CharField(max_length=50, widget=forms.TextInput(attrs={
        'class': 'w-full border border-gray-300 rounded-lg px-4 py-3 focus:ring-2 focus:ring-brand-amber focus:outline-none'
    }))
    last_name = forms.CharField(max_length=50, widget=forms.TextInput(attrs={
        'class': 'w-full border border-gray-300 rounded-lg px-4 py-3 focus:ring-2 focus:ring-brand-amber focus:outline-none'
    }))
    email = forms.EmailField(widget=forms.EmailInput(attrs={
        'class': 'w-full border border-gray-300 rounded-lg px-4 py-3 focus:ring-2 focus:ring-brand-amber focus:outline-none'
    }))
    phone = forms.CharField(max_length=20, widget=forms.TextInput(attrs={
        'class': 'w-full border border-gray-300 rounded-lg px-4 py-3 focus:ring-2 focus:ring-brand-amber focus:outline-none'
    }))
    
    # Shipping Address
    address_line_1 = forms.CharField(max_length=255, widget=forms.TextInput(attrs={
        'class': 'w-full border border-gray-300 rounded-lg px-4 py-3 focus:ring-2 focus:ring-brand-amber focus:outline-none',
        'placeholder': 'Street address, P.O. Box, etc.'
    }))
    address_line_2 = forms.CharField(max_length=255, required=False, widget=forms.TextInput(attrs={
        'class': 'w-full border border-gray-300 rounded-lg px-4 py-3 focus:ring-2 focus:ring-brand-amber focus:outline-none',
        'placeholder': 'Apartment, suite, unit, building, floor, etc.'
    }))
    city = forms.CharField(max_length=100, widget=forms.TextInput(attrs={
        'class': 'w-full border border-gray-300 rounded-lg px-4 py-3 focus:ring-2 focus:ring-brand-amber focus:outline-none'
    }))
    region = forms.ChoiceField(choices=REGION_CHOICES, widget=forms.Select(attrs={
        'class': 'w-full border border-gray-300 rounded-lg px-4 py-3 focus:ring-2 focus:ring-brand-amber focus:outline-none'
    }))
    
    # Order Notes
    notes = forms.CharField(required=False, widget=forms.Textarea(attrs={
        'class': 'w-full border border-gray-300 rounded-lg px-4 py-3 focus:ring-2 focus:ring-brand-amber focus:outline-none',
        'rows': 3,
        'placeholder': 'Special delivery instructions or notes about your order...'
    }))
    
    # Payment
    payment_method = forms.ChoiceField(choices=PAYMENT_CHOICES, widget=forms.RadioSelect)


class OrderTrackingForm(forms.Form):
    """Form for tracking orders by order number."""
    order_number = forms.CharField(max_length=20, widget=forms.TextInput(attrs={
        'class': 'w-full border border-gray-300 rounded-lg px-4 py-3 focus:ring-2 focus:ring-brand-amber focus:outline-none',
        'placeholder': 'e.g. MBX-20241201-1234'
    }))
    email = forms.EmailField(required=False, widget=forms.EmailInput(attrs={
        'class': 'w-full border border-gray-300 rounded-lg px-4 py-3 focus:ring-2 focus:ring-brand-amber focus:outline-none',
        'placeholder': 'Email used for order (optional)'
    }))


class OrderStatusUpdateForm(forms.Form):
    """Form for admin to update order status."""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('packed', 'Packed'),
        ('shipped', 'Shipped'),
        ('out_for_delivery', 'Out for Delivery'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
        ('refunded', 'Refunded'),
    ]
    
    status = forms.ChoiceField(choices=STATUS_CHOICES, widget=forms.Select(attrs={
        'class': 'w-full border border-gray-300 rounded-lg px-4 py-2 focus:ring-2 focus:ring-brand-amber focus:outline-none'
    }))
    note = forms.CharField(required=False, widget=forms.Textarea(attrs={
        'class': 'w-full border border-gray-300 rounded-lg px-4 py-2 focus:ring-2 focus:ring-brand-amber focus:outline-none',
        'rows': 2,
        'placeholder': 'Optional note...'
    }))
