from django import forms
from django.contrib.auth import get_user_model
from allauth.account.forms import SignupForm
from .models import Address

User = get_user_model()


class CustomSignupForm(SignupForm):
    """Extended signup form with first and last name and referral code."""
    first_name = forms.CharField(
        max_length=30,
        label='First Name',
        widget=forms.TextInput(attrs={'placeholder': 'First Name'})
    )
    last_name = forms.CharField(
        max_length=30,
        label='Last Name',
        widget=forms.TextInput(attrs={'placeholder': 'Last Name'})
    )
    referral_code = forms.CharField(
        max_length=50,
        label='Referral Code (Optional)',
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'Enter referral code if you have one',
            'help_text': 'Both you and your referrer will get bonus points!'
        })
    )

    def save(self, request):
        user = super().save(request)
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        
        # Track referral code if provided
        referral_code = self.cleaned_data.get('referral_code', '').strip()
        if referral_code:
            user.referral_code_used = referral_code
            
            # Try to find the referrer and create loyalty program
            from .models import LoyaltyProgram
            try:
                referrer_loyalty = LoyaltyProgram.objects.get(referral_code=referral_code)
                # Create/update user's loyalty program with referrer info
                loyalty, created = LoyaltyProgram.objects.get_or_create(user=user)
                loyalty.referred_by = referrer_loyalty.user
                loyalty.save()
                
                # Award points to both users
                from django.utils import timezone
                # Give new user signup bonus
                loyalty.points += 200  # Signup bonus
                loyalty.lifetime_points += 200
                loyalty.save()
                
                LoyaltyTransaction = __import__('accounts.models', fromlist=['LoyaltyTransaction']).LoyaltyTransaction
                LoyaltyTransaction.objects.create(
                    loyalty=loyalty,
                    transaction_type='bonus',
                    points=200,
                    reason='Signup bonus via referral'
                )
                
                # Give referrer bonus
                referrer_loyalty.points += 500  # Referral bonus
                referrer_loyalty.lifetime_points += 500
                referrer_loyalty.referral_count += 1
                referrer_loyalty.save()
                
                LoyaltyTransaction.objects.create(
                    loyalty=referrer_loyalty,
                    transaction_type='referral',
                    points=500,
                    reason=f'Referral bonus for {user.email}'
                )
            except LoyaltyProgram.DoesNotExist:
                pass  # Invalid referral code, continue without bonus
        
        user.save()
        return user


class ProfileForm(forms.ModelForm):
    """Form for updating user profile."""
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'phone']
        widgets = {
            'first_name': forms.TextInput(attrs={
                'class': 'w-full border border-gray-300 rounded-lg px-4 py-3 focus:ring-2 focus:ring-brand-amber focus:outline-none'
            }),
            'last_name': forms.TextInput(attrs={
                'class': 'w-full border border-gray-300 rounded-lg px-4 py-3 focus:ring-2 focus:ring-brand-amber focus:outline-none'
            }),
            'phone': forms.TextInput(attrs={
                'class': 'w-full border border-gray-300 rounded-lg px-4 py-3 focus:ring-2 focus:ring-brand-amber focus:outline-none'
            }),
        }


class AddressForm(forms.ModelForm):
    """Form for creating and updating addresses."""
    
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
    
    region = forms.ChoiceField(choices=REGION_CHOICES)
    
    class Meta:
        model = Address
        fields = ['address_type', 'full_name', 'phone', 'address_line_1', 'address_line_2', 
                  'city', 'region', 'postal_code', 'is_default']
        widgets = {
            'address_type': forms.Select(attrs={
                'class': 'w-full border border-gray-300 rounded-lg px-4 py-3 focus:ring-2 focus:ring-brand-amber focus:outline-none'
            }),
            'full_name': forms.TextInput(attrs={
                'class': 'w-full border border-gray-300 rounded-lg px-4 py-3 focus:ring-2 focus:ring-brand-amber focus:outline-none'
            }),
            'phone': forms.TextInput(attrs={
                'class': 'w-full border border-gray-300 rounded-lg px-4 py-3 focus:ring-2 focus:ring-brand-amber focus:outline-none'
            }),
            'address_line_1': forms.TextInput(attrs={
                'class': 'w-full border border-gray-300 rounded-lg px-4 py-3 focus:ring-2 focus:ring-brand-amber focus:outline-none',
                'placeholder': 'Street address, P.O. Box, etc.'
            }),
            'address_line_2': forms.TextInput(attrs={
                'class': 'w-full border border-gray-300 rounded-lg px-4 py-3 focus:ring-2 focus:ring-brand-amber focus:outline-none',
                'placeholder': 'Apartment, suite, unit, building, floor, etc.'
            }),
            'city': forms.TextInput(attrs={
                'class': 'w-full border border-gray-300 rounded-lg px-4 py-3 focus:ring-2 focus:ring-brand-amber focus:outline-none'
            }),
            'postal_code': forms.TextInput(attrs={
                'class': 'w-full border border-gray-300 rounded-lg px-4 py-3 focus:ring-2 focus:ring-brand-amber focus:outline-none'
            }),
            'is_default': forms.CheckboxInput(attrs={
                'class': 'w-4 h-4 text-brand-amber focus:ring-brand-amber border-gray-300 rounded'
            }),
        }
