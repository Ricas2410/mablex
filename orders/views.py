from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, HttpResponse
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from django.core.mail import send_mail, EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from decimal import Decimal
import requests
import json
import hashlib
import hmac
import logging

from .models import Order, OrderItem, OrderStatusHistory, PaystackTransaction
from cart.models import Cart, CartItem
from cart.views import get_or_create_cart
from shop.models import Coupon, Product, DeliveryZone, DeliveryRegion, ZoneDeliveryPrice
from accounts.models import Address

logger = logging.getLogger(__name__)


def calculate_shipping_cost(zone, cart):
    """
    Calculate shipping cost based on delivery zone and cart items' delivery categories.
    Uses the highest category price from all items in the cart.
    Checks for free delivery eligibility.
    
    Args:
        zone: DeliveryZone instance
        cart: Cart instance
    
    Returns:
        Decimal: Total shipping cost
    """
    if not zone or not cart.items.exists():
        return Decimal('0')
    
    # Check free delivery eligibility
    if zone.free_delivery_enabled and zone.free_delivery_min_amount:
        if cart.subtotal >= zone.free_delivery_min_amount:
            return Decimal('0')
    
    # Get the maximum delivery category from all cart items
    max_category = 'small'  # Default
    category_weight = {'small': 0, 'medium': 1, 'large': 2}
    
    for item in cart.items.all():
        if category_weight.get(item.product.delivery_category, 0) > category_weight.get(max_category, 0):
            max_category = item.product.delivery_category
    
    # Try to get zone-specific pricing for the max category
    try:
        zone_price = ZoneDeliveryPrice.objects.get(
            zone=zone,
            category__category_type=max_category,
            is_active=True
        )
        return zone_price.standard_cost
    except ZoneDeliveryPrice.DoesNotExist:
        # Fallback to zone's standard cost
        return zone.standard_cost


def checkout(request):
    """Checkout page."""
    cart = get_or_create_cart(request)
    
    if not cart.items.exists():
        messages.warning(request, 'Your cart is empty')
        return redirect('cart:cart')
    
    # Get coupon discount
    coupon_code = request.session.get('coupon_code')
    coupon = None
    reward_coupon = None
    discount = Decimal('0')

    if coupon_code:
        # First check regular coupons
        try:
            coupon = Coupon.objects.get(code=coupon_code)
            if coupon.is_valid:
                discount = coupon.calculate_discount(cart.subtotal)
            else:
                del request.session['coupon_code']
                coupon = None
        except Coupon.DoesNotExist:
            # Check reward coupons
            try:
                from accounts.models import RewardCoupon
                reward_coupon = RewardCoupon.objects.get(coupon_code=coupon_code)
                if request.user.is_authenticated and reward_coupon.can_be_used_by(request.user) and reward_coupon.status == 'active':
                    discount = reward_coupon.discount_value or reward_coupon.reward_product.voucher_amount
                else:
                    del request.session['coupon_code']
                    reward_coupon = None
            except RewardCoupon.DoesNotExist:
                if 'coupon_code' in request.session:
                    del request.session['coupon_code']
    
    # Get available delivery zones
    delivery_zones = DeliveryZone.objects.filter(is_active=True).order_by('region__order', 'order', 'name')
    
    # Prepare JSON data for JavaScript (all zones with details)
    import json
    all_zones_json = json.dumps([{
        'id': zone.id,
        'name': zone.name,
        'region': zone.region.name if zone.region else 'Other',
        'cost': str(zone.standard_cost),
        'estimate': zone.get_delivery_estimate(),
    } for zone in delivery_zones])
    
    # Group zones by region for template (if needed for other purposes)
    from django.db.models import Prefetch
    from shop.models import DeliveryRegion
    delivery_regions_qs = DeliveryRegion.objects.filter(
        is_active=True,
        zones__is_active=True
    ).distinct().order_by('order', 'name').prefetch_related(
        Prefetch('zones', DeliveryZone.objects.filter(is_active=True).order_by('order', 'name'))
    )
    
    # Determine selected delivery zone
    selected_zone_id = request.session.get('selected_delivery_zone_id')
    selected_zone = None
    
    # Priority: 1) Session, 2) User preference, 3) First available zone
    if selected_zone_id:
        selected_zone = delivery_zones.filter(id=selected_zone_id).first()
    
    if not selected_zone and request.user.is_authenticated:
        if request.user.preferred_delivery_zone and request.user.preferred_delivery_zone.is_active:
            selected_zone = request.user.preferred_delivery_zone
    
    if not selected_zone and delivery_zones.exists():
        selected_zone = delivery_zones.first()
    
    # Calculate shipping cost based on cart items' delivery categories
    shipping_cost = calculate_shipping_cost(selected_zone, cart)
    if not shipping_cost:
        shipping_cost = Decimal('15.00')  # Default fallback
    
    total = cart.subtotal - discount + shipping_cost
    
    # Pre-fill form for logged-in users
    initial_data = {}
    if request.user.is_authenticated:
        initial_data = {
            'email': request.user.email,
            'first_name': request.user.first_name,
            'last_name': request.user.last_name,
            'phone': request.user.phone,
        }
        # Get default address
        default_address = request.user.addresses.filter(is_default=True, address_type='shipping').first()
        if default_address:
            initial_data.update({
                'address_line_1': default_address.address_line_1,
                'address_line_2': default_address.address_line_2,
                'city': default_address.city,
                'region': default_address.region,
            })
    
    if request.method == 'POST':
        # Get the selected zone from POST for accurate shipping cost
        post_zone_id = request.POST.get('delivery_zone')
        if post_zone_id:
            post_zone = delivery_zones.filter(id=post_zone_id).first()
            if post_zone:
                selected_zone = post_zone
                shipping_cost = calculate_shipping_cost(post_zone, cart)
                if not shipping_cost:
                    shipping_cost = Decimal('15.00')
                total = cart.subtotal - discount + shipping_cost
        
        # Get city and region from selected zone or POST
        shipping_city = request.POST.get('city') or (selected_zone.name if selected_zone else '')
        shipping_region = request.POST.get('region') or (selected_zone.region.name if selected_zone and selected_zone.region else '')
        
        # Create order
        order = Order.objects.create(
            user=request.user if request.user.is_authenticated else None,
            email=request.POST.get('email'),
            first_name=request.POST.get('first_name'),
            last_name=request.POST.get('last_name'),
            phone=request.POST.get('phone'),
            shipping_address_line_1=request.POST.get('address_line_1'),
            shipping_address_line_2=request.POST.get('address_line_2', ''),
            shipping_city=shipping_city,
            shipping_region=shipping_region,
            subtotal=cart.subtotal,
            shipping_cost=shipping_cost,
            discount=discount,
            total=total,
            coupon=coupon,
            customer_notes=request.POST.get('notes', ''),
            payment_method=request.POST.get('payment_method', 'paystack_card'),
        )
        
        # Create order items
        for cart_item in cart.items.all():
            variation_info = ''
            if cart_item.variation:
                parts = []
                if cart_item.variation.size:
                    parts.append(f"Size: {cart_item.variation.size}")
                if cart_item.variation.color:
                    parts.append(f"Color: {cart_item.variation.color}")
                variation_info = ", ".join(parts)
            
            OrderItem.objects.create(
                order=order,
                product=cart_item.product,
                variation=cart_item.variation,
                product_name=cart_item.product.name,
                product_sku=cart_item.variation.get_sku() if cart_item.variation else cart_item.product.sku,
                variation_info=variation_info,
                quantity=cart_item.quantity,
                unit_price=cart_item.unit_price,
                total_price=cart_item.total_price,
            )
        
        # Create initial status history
        OrderStatusHistory.objects.create(
            order=order,
            status='pending',
            note='Order created, awaiting payment',
        )
        
        # Save delivery address and zone preference for authenticated users
        if request.user.is_authenticated:
            # Save delivery zone preference
            if selected_zone:
                request.user.preferred_delivery_zone = selected_zone
                request.user.save(update_fields=['preferred_delivery_zone'])
                logger.info(f"[CHECKOUT] Saved delivery zone preference for user {request.user.email}: {selected_zone.name}")
            
            # Check if user wants to save address (or auto-save)
            full_name = f"{request.POST.get('first_name')} {request.POST.get('last_name')}"
            address_data = {
                'address_line_1': request.POST.get('address_line_1'),
                'address_line_2': request.POST.get('address_line_2', ''),
                'city': request.POST.get('city'),
                'region': request.POST.get('region'),
            }
            
            # Try to find existing address with same details or create new
            existing_address = Address.objects.filter(
                user=request.user,
                address_type='shipping',
                address_line_1=address_data['address_line_1'],
                city=address_data['city'],
                region=address_data['region'],
            ).first()
            
            if not existing_address:
                # Create new address and set as default
                Address.objects.create(
                    user=request.user,
                    address_type='shipping',
                    full_name=full_name,
                    phone=request.POST.get('phone'),
                    address_line_1=address_data['address_line_1'],
                    address_line_2=address_data['address_line_2'],
                    city=address_data['city'],
                    region=address_data['region'],
                    is_default=True,
                )
                logger.info(f"[CHECKOUT] Saved delivery address for user {request.user.email}")
            else:
                # Update existing address
                existing_address.full_name = full_name
                existing_address.phone = request.POST.get('phone')
                existing_address.address_line_2 = address_data['address_line_2']
                existing_address.is_default = True
                existing_address.save()
                logger.info(f"[CHECKOUT] Updated delivery address for user {request.user.email}")
        
        # Store order ID in session for payment
        request.session['pending_order_id'] = order.id
        
        # Update coupon usage
        if coupon:
            coupon.usage_count += 1
            coupon.save()

        # Handle reward coupon usage
        if reward_coupon and request.user.is_authenticated:
            reward_coupon.mark_as_used(order)
        
        # Redirect to Paystack payment
        return redirect('orders:paystack_initialize')
    
    context = {
        'cart': cart,
        'coupon': coupon,
        'discount': discount,
        'shipping_cost': shipping_cost,
        'total': total,
        'initial_data': initial_data,
        'delivery_zones': delivery_zones,
        'delivery_zones_grouped': delivery_regions_qs,
        'selected_zone': selected_zone,
        'all_zones_json': all_zones_json,
        'paystack_public_key': settings.PAYSTACK_PUBLIC_KEY,
    }
    return render(request, 'orders/checkout.html', context)


def get_zones(request):
    """AJAX endpoint to get zones for a specific region."""
    region_id = request.GET.get('region_id')
    if not region_id:
        return JsonResponse({'success': False, 'message': 'Region ID is required'})
    
    zones = DeliveryZone.objects.filter(region_id=region_id, is_active=True).order_by('order', 'name')
    data = []
    for zone in zones:
        data.append({
            'id': zone.id,
            'name': zone.name,
            'cost': str(zone.standard_cost),
            'estimate': zone.get_delivery_estimate(),
            'express_available': zone.express_available,
            'express_cost': str(zone.express_cost) if zone.express_available else None,
        })
    
    return JsonResponse({'success': True, 'zones': data})


def paystack_initialize(request):
    """Initialize Paystack payment."""
    order_id = request.session.get('pending_order_id')
    if not order_id:
        messages.error(request, 'No pending order found')
        return redirect('cart:cart')
    
    order = get_object_or_404(Order, id=order_id)
    
    if order.payment_status == 'paid':
        messages.info(request, 'This order has already been paid')
        return redirect('orders:checkout_success', order_number=order.order_number)
    
    # Generate unique reference
    import uuid
    reference = f"MBX-{order.order_number}-{uuid.uuid4().hex[:8]}"
    
    # Amount in kobo (Paystack uses smallest currency unit)
    amount = int(order.total * 100)
    
    # Initialize payment with Paystack
    headers = {
        'Authorization': f'Bearer {settings.PAYSTACK_SECRET_KEY}',
        'Content-Type': 'application/json',
    }
    
    callback_url = request.build_absolute_uri('/orders/paystack/callback/')
    
    payload = {
        'email': order.email,
        'amount': amount,
        'reference': reference,
        'callback_url': callback_url,
        'currency': 'GHS',
        'metadata': {
            'order_number': order.order_number,
            'order_id': order.id,
            'custom_fields': [
                {'display_name': 'Order Number', 'variable_name': 'order_number', 'value': order.order_number},
            ]
        }
    }
    
    try:
        response = requests.post(
            'https://api.paystack.co/transaction/initialize',
            headers=headers,
            json=payload
        )
        response_data = response.json()
        
        if response_data.get('status'):
            # Store reference in order
            order.paystack_reference = reference
            order.save()
            
            # Redirect to Paystack checkout
            return redirect(response_data['data']['authorization_url'])
        else:
            logger.error(f"Paystack initialization failed: {response_data}")
            messages.error(request, 'Payment initialization failed. Please try again.')
            return redirect('orders:checkout')
    except Exception as e:
        logger.error(f"Paystack initialization error: {str(e)}")
        messages.error(request, 'Payment service unavailable. Please try again later.')
        return redirect('orders:checkout')


def paystack_callback(request):
    """Handle Paystack callback after payment."""
    reference = request.GET.get('reference')
    
    if not reference:
        messages.error(request, 'Invalid payment reference')
        return redirect('cart:cart')
    
    # Verify transaction with Paystack
    headers = {
        'Authorization': f'Bearer {settings.PAYSTACK_SECRET_KEY}',
    }
    
    try:
        response = requests.get(
            f'https://api.paystack.co/transaction/verify/{reference}',
            headers=headers
        )
        response_data = response.json()
        
        if response_data.get('status') and response_data['data']['status'] == 'success':
            # Get order from reference
            order = Order.objects.filter(paystack_reference=reference).first()
            
            if order:
                # Record transaction
                PaystackTransaction.objects.create(
                    order=order,
                    reference=reference,
                    amount=Decimal(response_data['data']['amount']) / 100,
                    status='success',
                    channel=response_data['data'].get('channel', ''),
                    gateway_response=json.dumps(response_data['data']),
                )
                
                # Mark order as paid
                order.mark_as_paid()
                order.payment_reference = reference
                order.save()
                
                # Update status history
                OrderStatusHistory.objects.create(
                    order=order,
                    status='processing',
                    note='Payment received via Paystack',
                )
                
                # Reduce stock
                for item in order.items.all():
                    if item.variation:
                        item.variation.stock -= item.quantity
                        item.variation.save()
                    elif item.product and item.product.track_inventory:
                        item.product.stock -= item.quantity
                        item.product.save()
                
                # Clear cart
                if 'pending_order_id' in request.session:
                    del request.session['pending_order_id']
                if 'coupon_code' in request.session:
                    del request.session['coupon_code']
                
                cart = get_or_create_cart(request)
                cart.clear()
                
                # Send order confirmation emails
                send_order_emails(order)
                
                messages.success(request, 'Payment successful! Your order has been confirmed.')
                return redirect('orders:checkout_success', order_number=order.order_number)
            else:
                messages.error(request, 'Order not found')
        else:
            messages.error(request, 'Payment verification failed')
    except Exception as e:
        logger.error(f"Paystack callback error: {str(e)}")
        messages.error(request, 'Error processing payment. Please contact support.')
    
    return redirect('cart:cart')


@csrf_exempt
def paystack_webhook(request):
    """Handle Paystack webhook notifications."""
    if request.method != 'POST':
        return HttpResponse(status=405)
    
    # Verify webhook signature
    paystack_signature = request.headers.get('X-Paystack-Signature')
    
    if paystack_signature:
        computed_signature = hmac.new(
            settings.PAYSTACK_SECRET_KEY.encode('utf-8'),
            request.body,
            hashlib.sha512
        ).hexdigest()
        
        if computed_signature != paystack_signature:
            return HttpResponse(status=400)
    
    try:
        payload = json.loads(request.body)
        event = payload.get('event')
        data = payload.get('data', {})
        
        if event == 'charge.success':
            reference = data.get('reference')
            order = Order.objects.filter(paystack_reference=reference).first()
            
            if order and order.payment_status != 'paid':
                order.mark_as_paid()
                order.payment_reference = reference
                order.save()
                
                # Send emails if not already sent
                if not order.order_email_sent:
                    send_order_emails(order)
        
        return HttpResponse(status=200)
    except Exception as e:
        logger.error(f"Paystack webhook error: {str(e)}")
        return HttpResponse(status=500)


def checkout_success(request, order_number):
    """Order confirmation page."""
    order = get_object_or_404(Order, order_number=order_number)
    
    # Only show to the order owner or if session matches
    if request.user.is_authenticated:
        if order.user and order.user != request.user:
            messages.error(request, 'You do not have permission to view this order')
            return redirect('shop:home')
    
    context = {
        'order': order,
    }
    return render(request, 'orders/checkout_success.html', context)


def order_tracking(request):
    """Order tracking search page with user order history."""
    order = None
    error = None
    user_orders = None
    
    # If user is logged in, show their order history
    if request.user.is_authenticated:
        user_orders = Order.objects.filter(user=request.user).order_by('-created_at')[:10]
    
    if request.method == 'POST' or request.GET.get('order_number'):
        order_number = request.POST.get('order_number') or request.GET.get('order_number')
        email = request.POST.get('email') or request.GET.get('email')
        
        if order_number:
            try:
                order = Order.objects.get(order_number=order_number.strip().upper())
                # Optionally verify email for security (skip for logged-in users viewing their own order)
                if request.user.is_authenticated and order.user == request.user:
                    pass  # Allow access to own orders
                elif email and order.email.lower() != email.lower():
                    order = None
                    error = 'Order not found. Please check your order number and email.'
            except Order.DoesNotExist:
                error = 'Order not found. Please check your order number.'
    
    context = {
        'order': order,
        'error': error,
        'user_orders': user_orders,
    }
    return render(request, 'orders/tracking.html', context)


def order_tracking_detail(request, order_number):
    """Order tracking detail page."""
    order = get_object_or_404(Order, order_number=order_number)
    
    context = {
        'order': order,
        'status_history': order.status_history.all(),
    }
    return render(request, 'orders/tracking_detail.html', context)


def send_order_emails(order):
    """Send order confirmation emails to customer and admin."""
    try:
        # Customer email
        subject = f'Order Confirmation - {order.order_number}'
        html_message = render_to_string('emails/order_confirmation.html', {'order': order})
        plain_message = strip_tags(html_message)
        
        send_mail(
            subject,
            plain_message,
            settings.DEFAULT_FROM_EMAIL,
            [order.email],
            html_message=html_message,
            fail_silently=False,
        )
        
        order.order_email_sent = True
        
        # Admin notification email
        admin_subject = f'New Order Received - {order.order_number}'
        admin_html = render_to_string('emails/admin_order_notification.html', {'order': order})
        admin_plain = strip_tags(admin_html)
        
        send_mail(
            admin_subject,
            admin_plain,
            settings.DEFAULT_FROM_EMAIL,
            [settings.ADMIN_EMAIL],
            html_message=admin_html,
            fail_silently=False,
        )
        
        order.admin_email_sent = True
        order.save()
        
        # Create in-app notification for registered users
        if order.user:
            from accounts.models import Notification
            Notification.create_order_notification(
                user=order.user,
                order=order,
                notification_type='order_placed',
                title='Order Placed Successfully!',
                message=f'Your order #{order.order_number} has been placed. Total: GH₵{order.total}. We\'ll notify you when it ships.'
            )
        
        logger.info(f"Order emails sent for {order.order_number}")
    except Exception as e:
        logger.error(f"Failed to send order emails for {order.order_number}: {str(e)}")


def send_order_status_notification(order, old_status):
    """Send notification when order status changes."""
    from accounts.models import Notification
    from django.core.mail import send_mail
    from django.template.loader import render_to_string
    from django.utils.html import strip_tags
    
    status_messages = {
        'confirmed': {
            'title': 'Order Confirmed!',
            'message': f'Great news! Your order #{order.order_number} has been confirmed and is being prepared.',
            'type': 'order_confirmed'
        },
        'processing': {
            'title': 'Order Being Processed',
            'message': f'Your order #{order.order_number} is now being processed and will be shipped soon.',
            'type': 'order_processing'
        },
        'shipped': {
            'title': 'Order Shipped!',
            'message': f'Your order #{order.order_number} has been shipped! Track your delivery in your account.',
            'type': 'order_shipped'
        },
        'delivered': {
            'title': 'Order Delivered!',
            'message': f'Your order #{order.order_number} has been delivered. We hope you love it!',
            'type': 'order_delivered'
        },
        'cancelled': {
            'title': 'Order Cancelled',
            'message': f'Your order #{order.order_number} has been cancelled. If you have questions, please contact us.',
            'type': 'order_cancelled'
        }
    }
    
    if order.status in status_messages and order.user:
        info = status_messages[order.status]
        
        # Create in-app notification
        Notification.create_order_notification(
            user=order.user,
            order=order,
            notification_type=info['type'],
            title=info['title'],
            message=info['message']
        )
        
        # Send email notification
        try:
            subject = f'{info["title"]} - Order #{order.order_number}'
            html_message = render_to_string('emails/order_status_update.html', {
                'order': order,
                'title': info['title'],
                'message': info['message']
            })
            plain_message = strip_tags(html_message)
            
            send_mail(
                subject,
                plain_message,
                settings.DEFAULT_FROM_EMAIL,
                [order.email],
                html_message=html_message,
                fail_silently=True,
            )
        except Exception as e:
            logger.error(f"Failed to send status email for {order.order_number}: {str(e)}")


@require_POST
def apply_coupon_checkout(request):
    """Apply coupon code from checkout page."""
    cart = get_or_create_cart(request)
    code = request.POST.get('coupon_code', '').strip().upper()

    if not code:
        return JsonResponse({'success': False, 'message': 'Please enter a coupon code'})

    # First check regular coupons
    try:
        coupon = Coupon.objects.get(code=code)

        if not coupon.is_valid:
            return JsonResponse({'success': False, 'message': 'This coupon is no longer valid'})
        elif cart.subtotal < coupon.minimum_order_amount:
            return JsonResponse({
                'success': False,
                'message': f'Minimum order amount for this coupon is GH₵{coupon.minimum_order_amount}'
            })
        else:
            request.session['coupon_code'] = code
            discount = coupon.calculate_discount(cart.subtotal)

            # Get current shipping cost from session or default
            selected_zone_id = request.session.get('selected_delivery_zone_id')
            shipping_cost = Decimal('15.00')
            if selected_zone_id:
                zone = DeliveryZone.objects.filter(id=selected_zone_id, is_active=True).first()
                if zone:
                    shipping_cost = zone.standard_cost

            total = cart.subtotal - discount + shipping_cost

            return JsonResponse({
                'success': True,
                'message': 'Coupon applied successfully!',
                'coupon_code': code,
                'discount': str(discount),
                'shipping_cost': str(shipping_cost),
                'subtotal': str(cart.subtotal),
                'total': str(total),
            })
    except Coupon.DoesNotExist:
        # If not a regular coupon, check reward coupons
        try:
            from accounts.models import RewardCoupon
            reward_coupon = RewardCoupon.objects.get(coupon_code=code)

            # Check if coupon can be used by current user
            if request.user.is_authenticated and not reward_coupon.can_be_used_by(request.user):
                return JsonResponse({'success': False, 'message': 'This coupon is not valid for your account'})

            if reward_coupon.status != 'active':
                return JsonResponse({'success': False, 'message': 'This coupon has already been used or expired'})

            # Apply reward coupon discount (fixed amount)
            discount = reward_coupon.discount_value or reward_coupon.reward_product.voucher_amount

            request.session['coupon_code'] = code

            # Get current shipping cost from session or default
            selected_zone_id = request.session.get('selected_delivery_zone_id')
            shipping_cost = Decimal('15.00')
            if selected_zone_id:
                zone = DeliveryZone.objects.filter(id=selected_zone_id, is_active=True).first()
                if zone:
                    shipping_cost = zone.standard_cost

            total = cart.subtotal - discount + shipping_cost

            return JsonResponse({
                'success': True,
                'message': 'Coupon applied successfully!',
                'coupon_code': code,
                'discount': str(discount),
                'shipping_cost': str(shipping_cost),
                'subtotal': str(cart.subtotal),
                'total': str(total),
            })

        except RewardCoupon.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Invalid coupon code'})


@require_POST
def remove_coupon_checkout(request):
    """Remove applied coupon from checkout page."""
    cart = get_or_create_cart(request)
    
    if 'coupon_code' in request.session:
        del request.session['coupon_code']
    
    # Get current shipping cost from session or default
    selected_zone_id = request.session.get('selected_delivery_zone_id')
    shipping_cost = Decimal('15.00')
    if selected_zone_id:
        zone = DeliveryZone.objects.filter(id=selected_zone_id, is_active=True).first()
        if zone:
            shipping_cost = zone.standard_cost
    
    total = cart.subtotal + shipping_cost
    
    return JsonResponse({
        'success': True,
        'message': 'Coupon removed',
        'discount': '0.00',
        'shipping_cost': str(shipping_cost),
        'subtotal': str(cart.subtotal),
        'total': str(total),
    })


@require_POST
def update_delivery_zone(request):
    """Update selected delivery zone and recalculate totals."""
    cart = get_or_create_cart(request)
    zone_id = request.POST.get('zone_id')
    
    if not zone_id:
        return JsonResponse({'success': False, 'message': 'No delivery zone specified'})
    
    try:
        zone = DeliveryZone.objects.get(id=zone_id, is_active=True)
        
        # Save to session
        request.session['selected_delivery_zone_id'] = zone.id
        
        # Calculate totals
        coupon_code = request.session.get('coupon_code')
        discount = Decimal('0')

        if coupon_code:
            # First check regular coupons
            try:
                coupon = Coupon.objects.get(code=coupon_code)
                if coupon.is_valid:
                    discount = coupon.calculate_discount(cart.subtotal)
            except Coupon.DoesNotExist:
                # Check reward coupons
                try:
                    from accounts.models import RewardCoupon
                    reward_coupon = RewardCoupon.objects.get(coupon_code=coupon_code)
                    if request.user.is_authenticated and reward_coupon.can_be_used_by(request.user) and reward_coupon.status == 'active':
                        discount = reward_coupon.discount_value or reward_coupon.reward_product.voucher_amount
                except RewardCoupon.DoesNotExist:
                    pass
        
        shipping_cost = calculate_shipping_cost(zone, cart)
        if not shipping_cost:
            shipping_cost = Decimal('15.00')
        
        total = cart.subtotal - discount + shipping_cost
        
        return JsonResponse({
            'success': True,
            'zone_id': zone.id,
            'zone_name': zone.name,
            'zone_region': zone.region.name if zone.region else '',
            'shipping_cost': str(shipping_cost),
            'delivery_estimate': zone.get_delivery_estimate(),
            'discount': str(discount),
            'subtotal': str(cart.subtotal),
            'total': str(total),
        })
    except DeliveryZone.DoesNotExist:
        return JsonResponse({'success': False, 'message': 'Invalid delivery zone'})
