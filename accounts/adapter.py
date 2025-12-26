from allauth.account.adapter import DefaultAccountAdapter
from allauth.account.signals import user_signed_up
from django.dispatch import receiver


class CustomAccountAdapter(DefaultAccountAdapter):
    """
    Custom adapter to handle additional signup logic like referral codes.
    """
    
    def save_user(self, request, user, form, commit=True):
        """
        Save the user with additional data from signup form.
        """
        # Call the parent save_user method first
        user = super().save_user(request, user, form, commit=False)
        
        # Save referral code if provided
        referral_code = form.cleaned_data.get('referral_code', '').strip()
        if referral_code:
            user.referral_code_used = referral_code
        
        # Save the user
        if commit:
            user.save()
        
        return user


@receiver(user_signed_up)
def handle_referral_code(sender, request, user, **kwargs):
    """
    Handle referral code after user signup.
    """
    referral_code = request.POST.get('referral_code', '').strip()
    if referral_code:
        user.referral_code_used = referral_code
        user.save()
