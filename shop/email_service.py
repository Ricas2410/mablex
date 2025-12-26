"""
Comprehensive email notification service for Mablex Store.
Handles all customer email communications.
"""

from django.core.mail import send_mail, EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


class EmailService:
    """Centralized email service for all notifications."""
    
    @staticmethod
    def send_email(subject, template_name, context, recipient_email, fail_silently=True):
        """
        Send HTML email with plain text fallback.
        
        Args:
            subject: Email subject line
            template_name: Path to HTML template (without .html extension)
            context: Dictionary of context variables for template
            recipient_email: Recipient email address
            fail_silently: Whether to suppress exceptions
        """
        try:
            # Render HTML content
            html_content = render_to_string(f'{template_name}.html', context)
            text_content = strip_tags(html_content)
            
            # Create email
            email = EmailMultiAlternatives(
                subject=subject,
                body=text_content,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[recipient_email]
            )
            email.attach_alternative(html_content, "text/html")
            email.send()
            
            logger.info(f"Email sent successfully to {recipient_email}: {subject}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email to {recipient_email}: {str(e)}")
            if not fail_silently:
                raise
            return False
    
    @classmethod
    def send_order_confirmation(cls, order):
        """Send order confirmation email to customer."""
        subject = f'Order Confirmation - {order.order_number} | Mablex Store'
        context = {
            'order': order,
            'site_name': 'Mablex Store',
            'support_email': settings.ADMIN_EMAIL,
        }
        return cls.send_email(subject, 'emails/order_confirmation', context, order.email)
    
    @classmethod
    def send_order_status_update(cls, order, old_status, new_status):
        """Send order status update email to customer."""
        status_messages = {
            'processing': 'Your order is being processed',
            'shipped': 'Your order has been shipped',
            'delivered': 'Your order has been delivered',
            'cancelled': 'Your order has been cancelled',
        }
        
        subject = f'{status_messages.get(new_status, "Order Update")} - {order.order_number}'
        context = {
            'order': order,
            'old_status': old_status,
            'new_status': new_status,
            'status_message': status_messages.get(new_status, 'Your order status has been updated'),
            'site_name': 'Mablex Store',
        }
        return cls.send_email(subject, 'emails/order_status_update', context, order.email)
    
    @classmethod
    def send_shipping_notification(cls, order, tracking_number=None):
        """Send shipping notification with tracking info."""
        subject = f'Your Order is On Its Way! - {order.order_number}'
        context = {
            'order': order,
            'tracking_number': tracking_number,
            'site_name': 'Mablex Store',
        }
        return cls.send_email(subject, 'emails/shipping_notification', context, order.email)
    
    @classmethod
    def send_welcome_email(cls, user):
        """Send welcome email to new users."""
        subject = 'Welcome to Mablex Store! 🎉'
        context = {
            'user': user,
            'site_name': 'Mablex Store',
        }
        return cls.send_email(subject, 'emails/welcome', context, user.email)
    
    @classmethod
    def send_password_reset_email(cls, user, reset_url):
        """Send password reset email."""
        subject = 'Reset Your Password - Mablex Store'
        context = {
            'user': user,
            'reset_url': reset_url,
            'site_name': 'Mablex Store',
        }
        return cls.send_email(subject, 'emails/password_reset', context, user.email)
    
    @classmethod
    def send_newsletter_confirmation(cls, email, subscriber_name=None):
        """Send newsletter subscription confirmation."""
        subject = 'Welcome to Mablex Store Newsletter! 📬'
        context = {
            'email': email,
            'name': subscriber_name or 'Valued Customer',
            'site_name': 'Mablex Store',
        }
        return cls.send_email(subject, 'emails/newsletter_confirmation', context, email)
    
    @classmethod
    def send_newsletter_broadcast(cls, email, subject_line, content):
        """Send newsletter broadcast to subscriber."""
        context = {
            'content': content,
            'site_name': 'Mablex Store',
            'unsubscribe_url': f'{settings.SITE_URL}/newsletter/unsubscribe/',
        }
        return cls.send_email(subject_line, 'emails/newsletter_broadcast', context, email)
    
    @classmethod
    def send_low_stock_alert(cls, product):
        """Send low stock alert to admin."""
        subject = f'Low Stock Alert: {product.name}'
        context = {
            'product': product,
            'site_name': 'Mablex Store',
        }
        return cls.send_email(subject, 'emails/low_stock_alert', context, settings.ADMIN_EMAIL)
    
    @classmethod
    def send_contact_form_notification(cls, name, email, subject_text, message):
        """Send contact form submission notification to admin."""
        subject = f'New Contact Form Submission: {subject_text}'
        context = {
            'name': name,
            'email': email,
            'subject': subject_text,
            'message': message,
            'site_name': 'Mablex Store',
        }
        return cls.send_email(subject, 'emails/contact_form_admin', context, settings.ADMIN_EMAIL)
    
    @classmethod
    def send_contact_form_confirmation(cls, name, email):
        """Send contact form confirmation to customer."""
        subject = 'We Received Your Message - Mablex Store'
        context = {
            'name': name,
            'site_name': 'Mablex Store',
        }
        return cls.send_email(subject, 'emails/contact_form_confirmation', context, email)
    
    @classmethod
    def send_order_reminder(cls, order):
        """Send reminder for pending orders."""
        subject = f'Complete Your Order - {order.order_number}'
        context = {
            'order': order,
            'site_name': 'Mablex Store',
        }
        return cls.send_email(subject, 'emails/order_reminder', context, order.email)
    
    @classmethod
    def send_review_request(cls, order):
        """Send review request after order delivery."""
        subject = f'How Was Your Experience? - {order.order_number}'
        context = {
            'order': order,
            'site_name': 'Mablex Store',
        }
        return cls.send_email(subject, 'emails/review_request', context, order.email)
    
    @classmethod
    def send_admin_order_notification(cls, order):
        """Send new order notification to admin."""
        subject = f'New Order Received - {order.order_number}'
        context = {
            'order': order,
            'site_name': 'Mablex Store',
        }
        return cls.send_email(subject, 'emails/admin_order_notification', context, settings.ADMIN_EMAIL)
    
    @classmethod
    def send_bulk_email(cls, subject, template_name, context, recipient_list):
        """Send bulk emails to multiple recipients."""
        success_count = 0
        for recipient in recipient_list:
            if cls.send_email(subject, template_name, context, recipient):
                success_count += 1
        
        logger.info(f"Bulk email sent: {success_count}/{len(recipient_list)} successful")
        return success_count


# Convenience functions for backward compatibility
def send_order_emails(order):
    """Send order confirmation emails."""
    EmailService.send_order_confirmation(order)
    EmailService.send_admin_order_notification(order)


def send_order_status_notification(order, old_status):
    """Send order status notification."""
    EmailService.send_order_status_update(order, old_status, order.status)
