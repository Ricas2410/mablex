from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.views.decorators.http import require_POST
from django.db.models import Sum, Count, Avg, F
from django.db.models.functions import TruncDate, TruncMonth
from django.utils import timezone
from django.conf import settings as django_settings
from datetime import timedelta
from decimal import Decimal
import json
import logging
import traceback

from shop.models import Product, Category, Brand, Review, Banner, Coupon, HomepageSection, SEOContent, DeliveryZone, DeliveryCategory, ZoneDeliveryPrice, DeliveryRegion, ProductImage, Promotion, ProductVariation
from orders.models import Order, OrderItem, OrderStatusHistory
from accounts.models import User
from dashboard.models import SiteSettings, HeroImage

# Setup logger for debugging image uploads
logger = logging.getLogger(__name__)


def upload_to_cloudinary(uploaded_file, folder='uploads'):
    """
    Upload a file directly to Cloudinary and return the URL.
    Returns None if Cloudinary is not configured or upload fails.
    """
    if not getattr(django_settings, 'CLOUDINARY_STORAGE', None):
        logger.warning("[CLOUDINARY_UPLOAD] Cloudinary not configured, skipping direct upload")
        return None
    
    try:
        import cloudinary.uploader
        
        logger.info(f"[CLOUDINARY_UPLOAD] Uploading {uploaded_file.name} to folder: {folder}")
        
        result = cloudinary.uploader.upload(
            uploaded_file,
            folder=folder,
            resource_type='image'
        )
        
        url = result.get('secure_url')
        logger.info(f"[CLOUDINARY_UPLOAD] Success! URL: {url}")
        return url
        
    except Exception as e:
        logger.error(f"[CLOUDINARY_UPLOAD] Failed: {str(e)}")
        logger.error(f"[CLOUDINARY_UPLOAD] Traceback: {traceback.format_exc()}")
        return None


def admin_required(view_func):
    """Decorator to check if user is staff."""
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated or not request.user.is_staff:
            messages.error(request, 'You do not have permission to access this page')
            return redirect('shop:home')
        return view_func(request, *args, **kwargs)
    return wrapper


@admin_required
def dashboard_home(request):
    """Admin dashboard home with analytics."""
    today = timezone.now().date()
    thirty_days_ago = today - timedelta(days=30)
    seven_days_ago = today - timedelta(days=7)
    
    # Sales metrics
    total_sales = Order.objects.filter(payment_status='paid').aggregate(
        total=Sum('total'))['total'] or Decimal('0')
    
    sales_today = Order.objects.filter(
        payment_status='paid',
        paid_at__date=today
    ).aggregate(total=Sum('total'))['total'] or Decimal('0')
    
    sales_this_month = Order.objects.filter(
        payment_status='paid',
        paid_at__month=today.month,
        paid_at__year=today.year
    ).aggregate(total=Sum('total'))['total'] or Decimal('0')
    
    # Order counts
    total_orders = Order.objects.count()
    pending_orders = Order.objects.filter(status='pending').count()
    processing_orders = Order.objects.filter(status='processing').count()
    shipped_orders = Order.objects.filter(status='shipped').count()
    delivered_orders = Order.objects.filter(status='delivered').count()
    
    # Products
    total_products = Product.objects.filter(is_active=True).count()
    low_stock_products = Product.objects.filter(
        is_active=True,
        track_inventory=True,
        stock__lte=F('low_stock_threshold')
    ).count()
    
    # Users
    total_users = User.objects.count()
    new_users_this_month = User.objects.filter(
        date_joined__month=today.month,
        date_joined__year=today.year
    ).count()
    
    # Recent orders
    recent_orders = Order.objects.order_by('-created_at')[:10]
    
    # Top selling products (last 30 days)
    top_products = OrderItem.objects.filter(
        order__payment_status='paid',
        order__created_at__gte=thirty_days_ago
    ).values('product__name', 'product__id').annotate(
        total_sold=Sum('quantity'),
        revenue=Sum('total_price')
    ).order_by('-total_sold')[:5]
    
    # Pending reviews
    pending_reviews = Review.objects.filter(is_approved=False).count()
    
    context = {
        'total_sales': total_sales,
        'sales_today': sales_today,
        'sales_this_month': sales_this_month,
        'total_orders': total_orders,
        'pending_orders': pending_orders,
        'processing_orders': processing_orders,
        'shipped_orders': shipped_orders,
        'delivered_orders': delivered_orders,
        'total_products': total_products,
        'low_stock_products': low_stock_products,
        'total_users': total_users,
        'new_users_this_month': new_users_this_month,
        'recent_orders': recent_orders,
        'top_products': top_products,
        'pending_reviews': pending_reviews,
    }
    return render(request, 'dashboard/home.html', context)


@admin_required
def sales_chart_data(request):
    """API endpoint for sales chart data."""
    days = int(request.GET.get('days', 30))
    end_date = timezone.now().date()
    start_date = end_date - timedelta(days=days)
    
    sales_data = Order.objects.filter(
        payment_status='paid',
        paid_at__date__gte=start_date,
        paid_at__date__lte=end_date
    ).annotate(
        date=TruncDate('paid_at')
    ).values('date').annotate(
        total=Sum('total'),
        count=Count('id')
    ).order_by('date')
    
    labels = []
    sales = []
    orders = []
    
    current_date = start_date
    sales_dict = {item['date']: item for item in sales_data}
    
    while current_date <= end_date:
        labels.append(current_date.strftime('%b %d'))
        if current_date in sales_dict:
            sales.append(float(sales_dict[current_date]['total']))
            orders.append(sales_dict[current_date]['count'])
        else:
            sales.append(0)
            orders.append(0)
        current_date += timedelta(days=1)
    
    return JsonResponse({
        'labels': labels,
        'sales': sales,
        'orders': orders,
    })


@admin_required
def orders_chart_data(request):
    """API endpoint for orders status chart."""
    status_counts = Order.objects.values('status').annotate(count=Count('id'))
    
    status_labels = {
        'pending': 'Pending',
        'processing': 'Processing',
        'packed': 'Packed',
        'shipped': 'Shipped',
        'out_for_delivery': 'Out for Delivery',
        'delivered': 'Delivered',
        'cancelled': 'Cancelled',
        'refunded': 'Refunded',
    }
    
    labels = []
    counts = []
    colors = ['#F59E0B', '#3B82F6', '#8B5CF6', '#06B6D4', '#10B981', '#22C55E', '#EF4444', '#6B7280']
    
    for i, item in enumerate(status_counts):
        labels.append(status_labels.get(item['status'], item['status']))
        counts.append(item['count'])
    
    return JsonResponse({
        'labels': labels,
        'data': counts,
        'colors': colors[:len(labels)],
    })


@admin_required
def product_by_sku(request):
    """API endpoint to fetch product details by SKU for promotions/sales."""
    sku = request.GET.get('sku', '').strip()
    
    if not sku:
        return JsonResponse({'error': 'SKU is required'}, status=400)
    
    try:
        product = Product.objects.select_related('category', 'brand').get(sku__iexact=sku)
        return JsonResponse({
            'success': True,
            'product': {
                'id': product.id,
                'name': product.name,
                'sku': product.sku,
                'price': str(product.price),
                'compare_at_price': str(product.compare_at_price) if product.compare_at_price else None,
                'stock': product.stock,
                'category': product.category.name if product.category else None,
                'category_id': product.category.id if product.category else None,
                'brand': product.brand.name if product.brand else None,
                'image': product.image.url if product.image else None,
                'is_active': product.is_active,
                'is_on_sale': product.is_on_sale,
                'discount_percentage': product.discount_percentage,
            }
        })
    except Product.DoesNotExist:
        return JsonResponse({'error': 'Product not found with this SKU'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@admin_required
def brands_by_category(request):
    """API endpoint to fetch brands filtered by category."""
    category_id = request.GET.get('category_id')
    
    if not category_id:
        # Return all active brands if no category specified
        brands = Brand.objects.filter(is_active=True).order_by('name')
    else:
        try:
            category = Category.objects.get(id=category_id)
            # Get brands associated with this category or its category_type
            # Also include brands with no category association (general brands)
            from django.db.models import Q
            brands = Brand.objects.filter(
                is_active=True
            ).filter(
                Q(categories=category) | 
                Q(categories__category_type=category.category_type) |
                Q(categories__isnull=True)
            ).distinct().order_by('name')
        except Category.DoesNotExist:
            brands = Brand.objects.filter(is_active=True).order_by('name')
    
    return JsonResponse({
        'brands': [
            {'id': b.id, 'name': b.name, 'slug': b.slug}
            for b in brands
        ]
    })


@admin_required
def category_info(request):
    """API endpoint to get category details for form configuration."""
    category_id = request.GET.get('category_id')
    
    if not category_id:
        return JsonResponse({'error': 'category_id is required'}, status=400)
    
    try:
        category = Category.objects.get(id=category_id)
        return JsonResponse({
            'id': category.id,
            'name': category.name,
            'category_type': category.category_type,
            'requires_gender': category.requires_gender,
            'supports_variants': category.supports_variants,
            'variant_attributes': category.get_variant_attributes(),
        })
    except Category.DoesNotExist:
        return JsonResponse({'error': 'Category not found'}, status=404)


# Product Management
@admin_required
def product_list(request):
    """List all products."""
    products = Product.objects.select_related('category', 'brand').order_by('-created_at')
    categories = Category.objects.filter(is_active=True)
    
    # Filters
    category_filter = request.GET.get('category')
    status = request.GET.get('status')
    search = request.GET.get('search')
    
    if category_filter:
        # Handle both ID and slug
        if category_filter.isdigit():
            products = products.filter(category_id=category_filter)
        else:
            products = products.filter(category__slug=category_filter)
    if status == 'active':
        products = products.filter(is_active=True)
    elif status == 'inactive':
        products = products.filter(is_active=False)
    elif status == 'low_stock':
        products = products.filter(stock__lte=F('low_stock_threshold'))
    if search:
        products = products.filter(name__icontains=search)
    
    context = {
        'products': products,
        'categories': categories,
    }
    return render(request, 'dashboard/products/list.html', context)


@admin_required
def product_list_by_category(request, category_type):
    """List products by category type."""
    products = Product.objects.filter(
        category__category_type=category_type
    ).select_related('category', 'brand').order_by('-created_at')
    
    context = {
        'products': products,
        'category_type': category_type,
        'category_name': dict(Category.CATEGORY_TYPES).get(category_type, category_type),
    }
    return render(request, 'dashboard/products/list_by_category.html', context)


@admin_required
def product_add(request):
    """Add new product."""
    categories = Category.objects.filter(is_active=True)
    brands = Brand.objects.filter(is_active=True)
    
    # Size choices for the form
    clothing_sizes = [('XS', 'XS'), ('S', 'S'), ('M', 'M'), ('L', 'L'), ('XL', 'XL'), ('XXL', 'XXL'), ('XXXL', 'XXXL')]
    shoe_sizes = [(str(i), str(i)) for i in range(36, 49)]
    
    if request.method == 'POST':
        # Get available sizes as list
        available_sizes = request.POST.getlist('available_sizes')
        product_name = request.POST.get('name', '').strip()
        product_sku = request.POST.get('sku', '').strip()
        
        # Helper function to return form with error modal
        def return_form_with_error(error_title, error_message):
            promotions = Promotion.objects.filter(is_active=True).order_by('-start_date')
            context = {
                'categories': categories,
                'brands': brands,
                'promotions': promotions,
                'clothing_sizes': clothing_sizes,
                'shoe_sizes': shoe_sizes,
                'form_data': request.POST,
                'error_modal': {
                    'show': True,
                    'title': error_title,
                    'message': error_message,
                }
            }
            return render(request, 'dashboard/products/form.html', context)
        
        # Validate product name - check for duplicates
        if not product_name:
            return return_form_with_error('Validation Error', 'Product name is required')
        
        # Check if product name already exists
        if Product.objects.filter(name__iexact=product_name).exists():
            return return_form_with_error(
                'Duplicate Product Name',
                f'A product with the name "{product_name}" already exists. Please use a different name.'
            )
        
        # Check if SKU already exists
        if product_sku and Product.objects.filter(sku__iexact=product_sku).exists():
            return return_form_with_error(
                'Duplicate SKU',
                f'A product with SKU "{product_sku}" already exists. Please use a different SKU.'
            )
        
        # Validate price fields
        try:
            price = float(request.POST.get('price', 0))
            if price <= 0:
                raise ValueError('Price must be greater than 0')
        except (ValueError, TypeError):
            return return_form_with_error(
                'Invalid Price',
                'Please enter a valid price greater than 0'
            )
        
        try:
            product = Product.objects.create(
                name=product_name,
                sku=product_sku,
                category_id=request.POST.get('category'),
                brand_id=request.POST.get('brand') or None,
                price=request.POST.get('price'),
                compare_at_price=request.POST.get('compare_at_price') or None,
                short_description=request.POST.get('short_description', ''),
                description=request.POST.get('description'),
                stock=request.POST.get('stock', 0),
                gender=request.POST.get('gender', 'unisex'),
                material=request.POST.get('material', ''),
                available_sizes=available_sizes,
                delivery_category=request.POST.get('delivery_category', 'small'),
            )

            # Handle size-specific stock (create ProductVariations)
            size_stocks_json = request.POST.get('size_stocks', '{}')
            try:
                size_stocks = json.loads(size_stocks_json)
                total_variation_stock = 0

                if size_stocks and isinstance(size_stocks, dict):
                    for size, stock in size_stocks.items():
                        ProductVariation.objects.create(
                            product=product,
                            size=size,
                            stock=int(stock),
                            price=product.price  # Same as base price by default
                        )
                        total_variation_stock += int(stock)
                    # Update main product stock to sum of variations
                    if total_variation_stock > 0:
                        product.stock = total_variation_stock
                        product.save()
                    logger.info(f"[PRODUCT_ADD] Created {len(size_stocks)} size variations with total stock {total_variation_stock}")
            except json.JSONDecodeError:
                logger.warning(f"[PRODUCT_ADD] Invalid size_stocks JSON: {size_stocks_json}")
            
            if request.FILES.get('image'):
                uploaded_file = request.FILES['image']
                logger.info(f"[IMAGE_UPLOAD] Product Add - File received: {uploaded_file.name}, size: {uploaded_file.size}, content_type: {uploaded_file.content_type}")
                logger.info(f"[IMAGE_UPLOAD] STORAGES: {getattr(django_settings, 'STORAGES', {}).get('default', 'NOT SET')}")
                logger.info(f"[IMAGE_UPLOAD] CLOUDINARY_STORAGE: {getattr(django_settings, 'CLOUDINARY_STORAGE', 'NOT SET')}")
                
                try:
                    product.image = uploaded_file
                    product.save()
                    logger.info(f"[IMAGE_UPLOAD] Product saved. Image URL: {product.image.url if product.image else 'NO IMAGE'}")
                except Exception as e:
                    logger.error(f"[IMAGE_UPLOAD] Error saving product image: {str(e)}")
                    logger.error(f"[IMAGE_UPLOAD] Traceback: {traceback.format_exc()}")
                    messages.error(request, f'Error uploading image: {str(e)}')
            
            # Handle multiple additional images
            additional_images = request.FILES.getlist('additional_images')
            if additional_images:
                logger.info(f"[IMAGE_UPLOAD] Processing {len(additional_images)} additional images")
                for img_file in additional_images:
                    try:
                        ProductImage.objects.create(product=product, image=img_file)
                        logger.info(f"[IMAGE_UPLOAD] Additional image saved: {img_file.name}")
                    except Exception as e:
                        logger.error(f"[IMAGE_UPLOAD] Error saving additional image {img_file.name}: {str(e)}")
            
            # Handle promotions
            promotion_ids = request.POST.getlist('promotions')
            if promotion_ids:
                for promo_id in promotion_ids:
                    try:
                        promo = Promotion.objects.get(id=promo_id)
                        promo.products.add(product)
                    except Promotion.DoesNotExist:
                        pass
            
            messages.success(request, f'Product "{product.name}" created successfully')
            return redirect('dashboard:product_list')
            
        except Exception as e:
            logger.error(f"[PRODUCT_ADD] Error creating product: {str(e)}")
            logger.error(f"[PRODUCT_ADD] Traceback: {traceback.format_exc()}")
            messages.error(request, f'Error creating product: {str(e)}')
            promotions = Promotion.objects.filter(is_active=True).order_by('-start_date')
            context = {
                'categories': categories,
                'brands': brands,
                'promotions': promotions,
                'clothing_sizes': clothing_sizes,
                'shoe_sizes': shoe_sizes,
            }
            return render(request, 'dashboard/products/form.html', context)
    
    # Get active promotions for the form
    promotions = Promotion.objects.filter(is_active=True).order_by('-start_date')
    
    context = {
        'categories': categories,
        'brands': brands,
        'promotions': promotions,
        'clothing_sizes': clothing_sizes,
        'shoe_sizes': shoe_sizes,
    }
    return render(request, 'dashboard/products/form.html', context)


@admin_required
def product_edit(request, pk):
    """Edit product."""
    product = get_object_or_404(Product, pk=pk)
    categories = Category.objects.filter(is_active=True)
    brands = Brand.objects.filter(is_active=True)
    
    # Size choices for the form
    clothing_sizes = [('XS', 'XS'), ('S', 'S'), ('M', 'M'), ('L', 'L'), ('XL', 'XL'), ('XXL', 'XXL'), ('XXXL', 'XXXL')]
    shoe_sizes = [(str(i), str(i)) for i in range(36, 49)]
    
    if request.method == 'POST':
        new_name = request.POST.get('name', product.name).strip()
        new_sku = request.POST.get('sku', product.sku).strip()
        
        # Helper function to return form with error modal
        def return_form_with_error(error_title, error_message):
            promotions = Promotion.objects.filter(is_active=True).order_by('-start_date')
            context = {
                'product': product,
                'categories': categories,
                'brands': brands,
                'promotions': promotions,
                'clothing_sizes': clothing_sizes,
                'shoe_sizes': shoe_sizes,
                'form_data': request.POST,
                'error_modal': {
                    'show': True,
                    'title': error_title,
                    'message': error_message,
                }
            }
            return render(request, 'dashboard/products/form.html', context)
        
        # Validate product name - check for duplicates (excluding current product)
        if not new_name:
            return return_form_with_error('Validation Error', 'Product name is required')
        
        # Check if product name already exists (excluding current product)
        if Product.objects.filter(name__iexact=new_name).exclude(pk=product.pk).exists():
            return return_form_with_error(
                'Duplicate Product Name',
                f'A product with the name "{new_name}" already exists. Please use a different name.'
            )
        
        # Check if SKU already exists (excluding current product)
        if Product.objects.filter(sku__iexact=new_sku).exclude(pk=product.pk).exists():
            return return_form_with_error(
                'Duplicate SKU',
                f'A product with SKU "{new_sku}" already exists. Please use a different SKU.'
            )
        
        # Validate price fields
        try:
            price = float(request.POST.get('price', product.price))
            if price <= 0:
                raise ValueError('Price must be greater than 0')
        except (ValueError, TypeError):
            return return_form_with_error(
                'Invalid Price',
                'Please enter a valid price greater than 0'
            )
        
        try:
            product.name = new_name
            product.sku = new_sku
            product.category_id = request.POST.get('category', product.category_id)
            product.brand_id = request.POST.get('brand') or None
            product.price = request.POST.get('price', product.price)
            product.compare_at_price = request.POST.get('compare_at_price') or None
            product.short_description = request.POST.get('short_description', '')
            product.description = request.POST.get('description', product.description)
            product.stock = request.POST.get('stock', product.stock)
            product.gender = request.POST.get('gender', product.gender)
            product.material = request.POST.get('material', '')
            product.available_sizes = request.POST.getlist('available_sizes')
            product.delivery_category = request.POST.get('delivery_category', product.delivery_category)
            product.is_active = request.POST.get('is_active') == 'on'
            product.is_featured = request.POST.get('is_featured') == 'on'
            product.is_trending = request.POST.get('is_trending') == 'on'
            product.is_flash_sale = request.POST.get('is_flash_sale') == 'on'
            product.is_deal = request.POST.get('is_deal') == 'on'
            product.is_pay_on_delivery = request.POST.get('is_pay_on_delivery') == 'on'
            
            # Handle main image removal
            if request.POST.get('remove_main_image') == 'true':
                if product.image:
                    try:
                        product.image.delete(save=False)
                        product.image = None
                        logger.info(f"[IMAGE_UPLOAD] Main image removed for product: {product.name}")
                    except Exception as e:
                        logger.error(f"[IMAGE_UPLOAD] Error removing main image: {str(e)}")
            
            if request.FILES.get('image'):
                uploaded_file = request.FILES['image']
                logger.info(f"[IMAGE_UPLOAD] Product Edit - File received: {uploaded_file.name}, size: {uploaded_file.size}, content_type: {uploaded_file.content_type}")
                logger.info(f"[IMAGE_UPLOAD] STORAGES: {getattr(django_settings, 'STORAGES', {}).get('default', 'NOT SET')}")
                logger.info(f"[IMAGE_UPLOAD] CLOUDINARY_STORAGE: {getattr(django_settings, 'CLOUDINARY_STORAGE', 'NOT SET')}")
                
                try:
                    product.image = uploaded_file
                except Exception as e:
                    logger.error(f"[IMAGE_UPLOAD] Error setting product image: {str(e)}")
                    logger.error(f"[IMAGE_UPLOAD] Traceback: {traceback.format_exc()}")
                    messages.error(request, f'Error uploading image: {str(e)}')
            
            try:
                product.save()
                if product.image:
                    logger.info(f"[IMAGE_UPLOAD] Product saved. Image URL: {product.image.url}")
            except Exception as e:
                logger.error(f"[IMAGE_UPLOAD] Error saving product: {str(e)}")
                logger.error(f"[IMAGE_UPLOAD] Traceback: {traceback.format_exc()}")
                messages.error(request, f'Error saving product: {str(e)}')
                return redirect('dashboard:product_edit', pk=pk)
            
            # Handle deletion of existing gallery images
            delete_images = request.POST.get('delete_images', '')
            if delete_images:
                delete_ids = [int(id) for id in delete_images.split(',') if id.strip().isdigit()]
                if delete_ids:
                    deleted_count = ProductImage.objects.filter(product=product, id__in=delete_ids).delete()[0]
                    logger.info(f"[IMAGE_UPLOAD] Deleted {deleted_count} existing gallery images")
            
            # Handle multiple additional images
            additional_images = request.FILES.getlist('additional_images')
            if additional_images:
                logger.info(f"[IMAGE_UPLOAD] Processing {len(additional_images)} additional images")
                for img_file in additional_images:
                    try:
                        ProductImage.objects.create(product=product, image=img_file)
                        logger.info(f"[IMAGE_UPLOAD] Additional image saved: {img_file.name}")
                    except Exception as e:
                        logger.error(f"[IMAGE_UPLOAD] Error saving additional image {img_file.name}: {str(e)}")
            
            # Handle size-specific stock (update/create ProductVariations)
            size_stocks_json = request.POST.get('size_stocks', '{}')
            try:
                size_stocks = json.loads(size_stocks_json)
                if size_stocks and isinstance(size_stocks, dict):
                    # Get existing variations
                    existing_variations = {v.size: v for v in product.variations.filter(size__isnull=False).exclude(size='')}
                    total_variation_stock = 0
                    
                    for size, stock in size_stocks.items():
                        stock_qty = int(stock)
                        total_variation_stock += stock_qty
                        
                        if size in existing_variations:
                            # Update existing variation
                            existing_variations[size].stock = stock_qty
                            existing_variations[size].save()
                        else:
                            # Create new variation
                            ProductVariation.objects.create(
                                product=product,
                                size=size,
                                stock=stock_qty,
                                price=product.price
                            )
                    
                    # Delete variations for sizes no longer selected
                    for size, variation in existing_variations.items():
                        if size not in size_stocks:
                            variation.delete()
                    
                    # Update main product stock to sum of variations
                    if total_variation_stock > 0:
                        product.stock = total_variation_stock
                        product.save()
                    
                    logger.info(f"[PRODUCT_EDIT] Updated size variations, total stock: {total_variation_stock}")
            except json.JSONDecodeError:
                logger.warning(f"[PRODUCT_EDIT] Invalid size_stocks JSON: {size_stocks_json}")
            
            # Handle promotions - clear existing and add selected
            promotion_ids = request.POST.getlist('promotions')
            # Remove product from all promotions first
            for promo in product.promotions.all():
                promo.products.remove(product)
            # Add to selected promotions
            if promotion_ids:
                for promo_id in promotion_ids:
                    try:
                        promo = Promotion.objects.get(id=promo_id)
                        promo.products.add(product)
                    except Promotion.DoesNotExist:
                        pass
            
            messages.success(request, f'Product "{product.name}" updated successfully')
            return redirect('dashboard:product_list')
            
        except Exception as e:
            logger.error(f"[PRODUCT_EDIT] Error updating product: {str(e)}")
            logger.error(f"[PRODUCT_EDIT] Traceback: {traceback.format_exc()}")
            messages.error(request, f'Error updating product: {str(e)}')
            promotions = Promotion.objects.filter(is_active=True).order_by('-start_date')
            context = {
                'product': product,
                'categories': categories,
                'brands': brands,
                'promotions': promotions,
                'clothing_sizes': clothing_sizes,
                'shoe_sizes': shoe_sizes,
            }
            return render(request, 'dashboard/products/form.html', context)
    
    # Get active promotions for the form
    promotions = Promotion.objects.filter(is_active=True).order_by('-start_date')
    
    context = {
        'product': product,
        'categories': categories,
        'brands': brands,
        'promotions': promotions,
        'clothing_sizes': clothing_sizes,
        'shoe_sizes': shoe_sizes,
    }
    return render(request, 'dashboard/products/form.html', context)


@admin_required
@require_POST
def product_delete(request, pk):
    """Delete product."""
    product = get_object_or_404(Product, pk=pk)
    name = product.name
    product.delete()
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'message': f'Product "{name}" deleted'})
    
    messages.success(request, f'Product "{name}" deleted')
    return redirect('dashboard:product_list')


# Category Management
@admin_required
def category_list(request):
    """List all categories."""
    categories = Category.objects.all().order_by('order', 'name')
    return render(request, 'dashboard/categories/list.html', {'categories': categories})


@admin_required
def category_add(request):
    """Add new category."""
    parent_categories = Category.objects.filter(parent__isnull=True)
    
    if request.method == 'POST':
        category = Category.objects.create(
            name=request.POST.get('name'),
            category_type=request.POST.get('category_type', 'general'),
            parent_id=request.POST.get('parent') or None,
            description=request.POST.get('description', ''),
            is_active=request.POST.get('is_active') == 'on',
            requires_gender=request.POST.get('requires_gender') == 'on',
            order=request.POST.get('order', 0),
        )
        # Handle image upload
        if request.FILES.get('image'):
            category.image = request.FILES['image']
            category.save()
        
        messages.success(request, 'Category created successfully')
        return redirect('dashboard:category_list')
    
    return render(request, 'dashboard/categories/form.html', {'parent_categories': parent_categories})


@admin_required
def category_edit(request, pk):
    """Edit category."""
    category = get_object_or_404(Category, pk=pk)
    parent_categories = Category.objects.filter(parent__isnull=True).exclude(pk=pk)
    
    if request.method == 'POST':
        category.name = request.POST.get('name', category.name)
        category.category_type = request.POST.get('category_type', category.category_type)
        category.parent_id = request.POST.get('parent') or None
        category.description = request.POST.get('description', '')
        category.is_active = request.POST.get('is_active') == 'on'
        category.requires_gender = request.POST.get('requires_gender') == 'on'
        category.order = request.POST.get('order', 0)
        
        # Handle image upload
        if request.FILES.get('image'):
            category.image = request.FILES['image']
        # Handle image removal
        elif request.POST.get('remove_image') == 'on' and category.image:
            category.image.delete(save=False)
            category.image = None
        
        category.save()
        
        messages.success(request, 'Category updated successfully')
        return redirect('dashboard:category_list')
    
    return render(request, 'dashboard/categories/form.html', {
        'category': category,
        'parent_categories': parent_categories,
    })


@admin_required
@require_POST
def category_delete(request, pk):
    """Delete category."""
    category = get_object_or_404(Category, pk=pk)
    category.delete()
    messages.success(request, 'Category deleted')
    return redirect('dashboard:category_list')


# Order Management
@admin_required
def order_list(request):
    """List all orders."""
    orders = Order.objects.order_by('-created_at')
    
    # Filters
    status = request.GET.get('status')
    payment_status = request.GET.get('payment_status')
    search = request.GET.get('search')
    
    if status:
        orders = orders.filter(status=status)
    if payment_status:
        orders = orders.filter(payment_status=payment_status)
    if search:
        orders = orders.filter(order_number__icontains=search) | orders.filter(email__icontains=search)
    
    context = {
        'orders': orders,
        'status_choices': Order.STATUS_CHOICES,
        'payment_status_choices': Order.PAYMENT_STATUS_CHOICES,
    }
    return render(request, 'dashboard/orders/list.html', context)


@admin_required
def order_detail(request, pk):
    """Order detail view."""
    order = get_object_or_404(Order, pk=pk)
    return render(request, 'dashboard/orders/detail.html', {'order': order})


@admin_required
@require_POST
def order_update_status(request, pk):
    """Update order status."""
    order = get_object_or_404(Order, pk=pk)
    new_status = request.POST.get('status')
    note = request.POST.get('note', '')
    
    if new_status and new_status in dict(Order.STATUS_CHOICES):
        old_status = order.status
        order.update_status(new_status)
        
        OrderStatusHistory.objects.create(
            order=order,
            status=new_status,
            note=note,
            created_by=request.user,
        )
        
        messages.success(request, f'Order status updated from {old_status} to {new_status}')
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True})
    
    return redirect('dashboard:order_detail', pk=pk)


# User Management
@admin_required
def user_list(request):
    """List all users."""
    users = User.objects.order_by('-date_joined')
    
    search = request.GET.get('search')
    if search:
        users = users.filter(email__icontains=search) | users.filter(first_name__icontains=search)
    
    return render(request, 'dashboard/users/list.html', {'users': users})


@admin_required
def user_detail(request, pk):
    """User detail view."""
    user = get_object_or_404(User, pk=pk)
    orders = Order.objects.filter(user=user).order_by('-created_at')[:10]
    return render(request, 'dashboard/users/detail.html', {'user_obj': user, 'orders': orders})


# Review Management
@admin_required
def review_list(request):
    """List all reviews."""
    reviews = Review.objects.select_related('product', 'user').order_by('-created_at')
    
    status = request.GET.get('status')
    if status == 'pending':
        reviews = reviews.filter(is_approved=False)
    elif status == 'approved':
        reviews = reviews.filter(is_approved=True)
    
    return render(request, 'dashboard/reviews/list.html', {'reviews': reviews})


@admin_required
@require_POST
def review_approve(request, pk):
    """Approve a review."""
    review = get_object_or_404(Review, pk=pk)
    review.is_approved = True
    review.save()
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True})
    
    messages.success(request, 'Review approved')
    return redirect('dashboard:review_list')


@admin_required
@require_POST
def review_reject(request, pk):
    """Reject a review (mark as not approved)."""
    review = get_object_or_404(Review, pk=pk)
    review.is_approved = False
    review.save()
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True})
    
    messages.success(request, 'Review rejected')
    return redirect('dashboard:review_list')


@admin_required
@require_POST
def review_delete(request, pk):
    """Delete a review permanently."""
    review = get_object_or_404(Review, pk=pk)
    review.delete()
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True})
    
    messages.success(request, 'Review deleted')
    return redirect('dashboard:review_list')


@admin_required
def review_detail(request, pk):
    """View and manage a single review."""
    review = get_object_or_404(Review, pk=pk)
    return render(request, 'dashboard/reviews/detail.html', {'review': review})


@admin_required
@require_POST
def review_reply(request, pk):
    """Add admin reply to a review."""
    from django.utils import timezone
    
    review = get_object_or_404(Review, pk=pk)
    admin_reply = request.POST.get('admin_reply', '').strip()
    
    if admin_reply:
        review.admin_reply = admin_reply
        review.admin_reply_at = timezone.now()
        review.save()
        messages.success(request, 'Reply added successfully')
    else:
        # Clear reply if empty
        review.admin_reply = ''
        review.admin_reply_at = None
        review.save()
        messages.success(request, 'Reply removed')
    
    # Check if we should redirect back to detail or list
    if request.POST.get('from_detail'):
        return redirect('dashboard:review_detail', pk=pk)
    return redirect('dashboard:review_list')


# Coupon Management
@admin_required
def coupon_list(request):
    """List all coupons."""
    coupons = Coupon.objects.order_by('-created_at')
    return render(request, 'dashboard/coupons/list.html', {'coupons': coupons})


@admin_required
def coupon_add(request):
    """Add new coupon."""
    if request.method == 'POST':
        Coupon.objects.create(
            code=request.POST.get('code').upper(),
            description=request.POST.get('description', ''),
            discount_type=request.POST.get('discount_type', 'percentage'),
            discount_value=request.POST.get('discount_value'),
            minimum_order_amount=request.POST.get('minimum_order_amount', 0),
            maximum_discount=request.POST.get('maximum_discount') or None,
            usage_limit=request.POST.get('usage_limit') or None,
            is_active=request.POST.get('is_active') == 'on',
            valid_from=request.POST.get('valid_from'),
            valid_until=request.POST.get('valid_until'),
        )
        messages.success(request, 'Coupon created successfully')
        return redirect('dashboard:coupon_list')
    
    return render(request, 'dashboard/coupons/form.html')


@admin_required
def coupon_edit(request, pk):
    """Edit coupon."""
    coupon = get_object_or_404(Coupon, pk=pk)
    
    if request.method == 'POST':
        coupon.code = request.POST.get('code', coupon.code).upper()
        coupon.description = request.POST.get('description', '')
        coupon.discount_type = request.POST.get('discount_type', coupon.discount_type)
        coupon.discount_value = request.POST.get('discount_value', coupon.discount_value)
        coupon.minimum_order_amount = request.POST.get('minimum_order_amount', 0)
        coupon.maximum_discount = request.POST.get('maximum_discount') or None
        coupon.usage_limit = request.POST.get('usage_limit') or None
        coupon.is_active = request.POST.get('is_active') == 'on'
        coupon.valid_from = request.POST.get('valid_from')
        coupon.valid_until = request.POST.get('valid_until')
        coupon.save()
        
        messages.success(request, 'Coupon updated successfully')
        return redirect('dashboard:coupon_list')
    
    return render(request, 'dashboard/coupons/form.html', {'coupon': coupon})


@admin_required
@require_POST
def coupon_delete(request, pk):
    """Delete coupon."""
    coupon = get_object_or_404(Coupon, pk=pk)
    coupon.delete()
    messages.success(request, 'Coupon deleted')
    return redirect('dashboard:coupon_list')


# Banner Management
@admin_required
def banner_list(request):
    """List all banners."""
    banners = Banner.objects.order_by('order', '-created_at')
    return render(request, 'dashboard/banners/list.html', {'banners': banners})


@admin_required
def banner_add(request):
    """Add new banner."""
    if request.method == 'POST':
        banner = Banner.objects.create(
            title=request.POST.get('title'),
            subtitle=request.POST.get('subtitle', ''),
            link=request.POST.get('link', ''),
            button_text=request.POST.get('button_text', 'Shop Now'),
            position=request.POST.get('position', 'hero'),
            order=request.POST.get('order', 0),
            is_active=request.POST.get('is_active') == 'on',
        )
        
        if request.FILES.get('image'):
            banner.image = request.FILES['image']
            banner.save()
        
        messages.success(request, 'Banner created successfully')
        return redirect('dashboard:banner_list')
    
    return render(request, 'dashboard/banners/form.html')


@admin_required
def banner_edit(request, pk):
    """Edit banner."""
    banner = get_object_or_404(Banner, pk=pk)
    
    if request.method == 'POST':
        banner.title = request.POST.get('title', banner.title)
        banner.subtitle = request.POST.get('subtitle', '')
        banner.link = request.POST.get('link', '')
        banner.button_text = request.POST.get('button_text', 'Shop Now')
        banner.position = request.POST.get('position', banner.position)
        banner.order = request.POST.get('order', 0)
        banner.is_active = request.POST.get('is_active') == 'on'
        
        if request.FILES.get('image'):
            banner.image = request.FILES['image']
        
        banner.save()
        messages.success(request, 'Banner updated successfully')
        return redirect('dashboard:banner_list')
    
    return render(request, 'dashboard/banners/form.html', {'banner': banner})


@admin_required
@require_POST
def banner_delete(request, pk):
    """Delete banner."""
    banner = get_object_or_404(Banner, pk=pk)
    banner.delete()
    messages.success(request, 'Banner deleted')
    return redirect('dashboard:banner_list')


# Brands
@admin_required
def brand_list(request):
    """List all brands."""
    brands = Brand.objects.annotate(product_count=Count('products')).order_by('name')
    return render(request, 'dashboard/brands/list.html', {'brands': brands})


@admin_required
def brand_add(request):
    """Add new brand."""
    categories = Category.objects.filter(is_active=True).order_by('name')
    
    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description', '')
        logo = request.FILES.get('logo')
        is_active = request.POST.get('is_active') == 'on'
        
        brand = Brand.objects.create(
            name=name,
            description=description,
            logo=logo,
            is_active=is_active
        )
        
        # Handle category associations
        category_ids = request.POST.getlist('categories')
        if category_ids:
            brand.categories.set(category_ids)
        
        messages.success(request, f'Brand "{brand.name}" created successfully!')
        return redirect('dashboard:brand_list')
    
    return render(request, 'dashboard/brands/form.html', {'brand': None, 'categories': categories})


@admin_required
def brand_edit(request, pk):
    """Edit brand."""
    brand = get_object_or_404(Brand, pk=pk)
    categories = Category.objects.filter(is_active=True).order_by('name')
    
    if request.method == 'POST':
        brand.name = request.POST.get('name', brand.name)
        brand.description = request.POST.get('description', '')
        if request.FILES.get('logo'):
            brand.logo = request.FILES['logo']
        brand.is_active = request.POST.get('is_active') == 'on'
        brand.save()
        
        # Handle category associations
        category_ids = request.POST.getlist('categories')
        brand.categories.set(category_ids)  # This handles clearing and setting
        
        messages.success(request, f'Brand "{brand.name}" updated successfully!')
        return redirect('dashboard:brand_list')
    
    return render(request, 'dashboard/brands/form.html', {'brand': brand, 'categories': categories})


@admin_required
@require_POST
def brand_delete(request, pk):
    """Delete brand."""
    brand = get_object_or_404(Brand, pk=pk)
    brand.delete()
    messages.success(request, 'Brand deleted')
    return redirect('dashboard:brand_list')


# Settings
@admin_required
def site_settings(request):
    """Admin settings page."""
    # Get directly from database, not cache, to ensure we have fresh data
    settings_obj, _ = SiteSettings.objects.get_or_create(pk=1)
    
    if request.method == 'POST':
        section = request.POST.get('section', '')
        
        if section == 'basic':
            settings_obj.site_name = request.POST.get('site_name', settings_obj.site_name)
            settings_obj.site_tagline = request.POST.get('site_tagline', settings_obj.site_tagline)
            settings_obj.site_description = request.POST.get('site_description', settings_obj.site_description)
            settings_obj.site_keywords = request.POST.get('site_keywords', settings_obj.site_keywords)
            if request.FILES.get('logo'):
                settings_obj.logo = request.FILES['logo']
            if request.FILES.get('favicon'):
                settings_obj.favicon = request.FILES['favicon']
            messages.success(request, 'Basic settings updated successfully!')
        
        elif section == 'contact':
            settings_obj.contact_email = request.POST.get('contact_email', settings_obj.contact_email)
            settings_obj.contact_phone = request.POST.get('contact_phone', settings_obj.contact_phone)
            settings_obj.contact_phone_2 = request.POST.get('contact_phone_2', '')
            settings_obj.whatsapp_number = request.POST.get('whatsapp_number', settings_obj.whatsapp_number)
            settings_obj.address = request.POST.get('address', settings_obj.address)
            settings_obj.business_hours = request.POST.get('business_hours', settings_obj.business_hours)
            settings_obj.google_maps_embed = request.POST.get('google_maps_embed', '')
            messages.success(request, 'Contact settings updated successfully!')
        
        elif section == 'social':
            settings_obj.facebook_url = request.POST.get('facebook_url', '')
            settings_obj.instagram_url = request.POST.get('instagram_url', '')
            settings_obj.twitter_url = request.POST.get('twitter_url', '')
            settings_obj.tiktok_url = request.POST.get('tiktok_url', '')
            settings_obj.youtube_url = request.POST.get('youtube_url', '')
            settings_obj.linkedin_url = request.POST.get('linkedin_url', '')
            messages.success(request, 'Social media links updated successfully!')
        
        elif section == 'hero':
            settings_obj.hero_title = request.POST.get('hero_title', settings_obj.hero_title)
            settings_obj.hero_subtitle = request.POST.get('hero_subtitle', settings_obj.hero_subtitle)
            settings_obj.hero_button_text = request.POST.get('hero_button_text', settings_obj.hero_button_text)
            settings_obj.hero_button_link = request.POST.get('hero_button_link', settings_obj.hero_button_link)
            if request.FILES.get('hero_image'):
                settings_obj.hero_image = request.FILES['hero_image']
            messages.success(request, 'Hero section updated successfully!')
        
        elif section == 'hero_images':
            from django.core.cache import cache
            
            # Handle deletion
            delete_id = request.POST.get('delete_hero_image')
            if delete_id:
                HeroImage.objects.filter(id=delete_id, site_settings=settings_obj).delete()
                cache.delete('homepage_data')
                messages.success(request, 'Hero image deleted successfully!')
            
            # Handle update existing hero image
            elif request.POST.get('update_hero_image'):
                hero_id = request.POST.get('update_hero_image')
                try:
                    hero_image = HeroImage.objects.get(id=hero_id, site_settings=settings_obj)
                    hero_image.title = request.POST.get('hero_title', '')
                    hero_image.subtitle = request.POST.get('hero_subtitle', '')
                    hero_image.button_text = request.POST.get('hero_button_text', 'Shop Now')
                    hero_image.button_link = request.POST.get('hero_button_link', '/shop/')
                    hero_image.is_active = request.POST.get('hero_active') == 'on'
                    hero_image.order = int(request.POST.get('hero_order') or 0)
                    hero_image.save()
                    cache.delete('homepage_data')
                    messages.success(request, 'Hero image updated successfully!')
                except HeroImage.DoesNotExist:
                    messages.error(request, 'Hero image not found.')
            
            # Handle new hero image
            elif request.FILES.get('new_hero_image'):
                uploaded_file = request.FILES['new_hero_image']
                logger.info(f"[IMAGE_UPLOAD] Hero Image - File received: {uploaded_file.name}, size: {uploaded_file.size}, content_type: {uploaded_file.content_type}")
                logger.info(f"[IMAGE_UPLOAD] STORAGES: {getattr(django_settings, 'STORAGES', {}).get('default', 'NOT SET')}")
                logger.info(f"[IMAGE_UPLOAD] CLOUDINARY_STORAGE: {getattr(django_settings, 'CLOUDINARY_STORAGE', 'NOT SET')}")
                
                title = request.POST.get('new_hero_title', '')
                subtitle = request.POST.get('new_hero_subtitle', '')
                button_text = request.POST.get('new_hero_button_text', 'Shop Now')
                button_link = request.POST.get('new_hero_button_link', '/shop/')
                is_active = request.POST.get('new_hero_active') == 'on'
                order = int(request.POST.get('new_hero_order') or 0)
                
                try:
                    hero_img = HeroImage.objects.create(
                        site_settings=settings_obj,
                        image=uploaded_file,
                        title=title,
                        subtitle=subtitle,
                        button_text=button_text,
                        button_link=button_link,
                        is_active=is_active,
                        order=order
                    )
                    logger.info(f"[IMAGE_UPLOAD] Hero image saved. Image URL: {hero_img.image.url if hero_img.image else 'NO IMAGE'}")
                    cache.delete('homepage_data')
                    messages.success(request, 'Hero image added successfully!')
                except Exception as e:
                    logger.error(f"[IMAGE_UPLOAD] Error saving hero image: {str(e)}")
                    logger.error(f"[IMAGE_UPLOAD] Traceback: {traceback.format_exc()}")
                    messages.error(request, f'Error uploading hero image: {str(e)}')
        
        elif section == 'announcement':
            settings_obj.announcement_enabled = request.POST.get('announcement_enabled') == 'on'
            settings_obj.announcement_text = request.POST.get('announcement_text', settings_obj.announcement_text)
            settings_obj.announcement_link = request.POST.get('announcement_link', '')
            settings_obj.announcement_bg_color = request.POST.get('announcement_bg_color', '#1a1a1a')
            messages.success(request, 'Announcement bar updated successfully!')
        
        elif section == 'shipping':
            settings_obj.default_shipping_cost = Decimal(request.POST.get('default_shipping_cost', '20'))
            settings_obj.free_shipping_threshold = Decimal(request.POST.get('free_shipping_threshold', '100'))
            settings_obj.express_shipping_cost = Decimal(request.POST.get('express_shipping_cost', '50'))
            settings_obj.min_order_amount = Decimal(request.POST.get('min_order_amount', '0'))
            settings_obj.low_stock_threshold = int(request.POST.get('low_stock_threshold', '5'))
            messages.success(request, 'Shipping settings updated successfully!')
        
        elif section == 'email':
            settings_obj.order_notification_email = request.POST.get('order_notification_email', '')
            settings_obj.send_order_confirmation = request.POST.get('send_order_confirmation') == 'on'
            settings_obj.send_shipping_updates = request.POST.get('send_shipping_updates') == 'on'
            messages.success(request, 'Email settings updated successfully!')
        
        elif section == 'footer':
            settings_obj.footer_about = request.POST.get('footer_about', settings_obj.footer_about)
            settings_obj.footer_copyright = request.POST.get('footer_copyright', settings_obj.footer_copyright)
            messages.success(request, 'Footer settings updated successfully!')
        
        elif section == 'seo':
            settings_obj.canonical_domain = request.POST.get('canonical_domain', settings_obj.canonical_domain)
            settings_obj.google_analytics_id = request.POST.get('google_analytics_id', '')
            settings_obj.facebook_pixel_id = request.POST.get('facebook_pixel_id', '')
            settings_obj.robots_index = request.POST.get('robots_index') == 'on'
            messages.success(request, 'SEO settings updated successfully!')
        
        elif section == 'pwa':
            settings_obj.pwa_enabled = request.POST.get('pwa_enabled') == 'on'
            settings_obj.pwa_name = request.POST.get('pwa_name', settings_obj.pwa_name)
            settings_obj.pwa_short_name = request.POST.get('pwa_short_name', settings_obj.pwa_short_name)
            settings_obj.pwa_theme_color = request.POST.get('pwa_theme_color', '#F59E0B')
            settings_obj.pwa_background_color = request.POST.get('pwa_background_color', '#FFFFFF')
            if request.FILES.get('pwa_icon_192'):
                settings_obj.pwa_icon_192 = request.FILES['pwa_icon_192']
            if request.FILES.get('pwa_icon_512'):
                settings_obj.pwa_icon_512 = request.FILES['pwa_icon_512']
            messages.success(request, 'PWA settings updated successfully!')
        
        elif section == 'maintenance':
            settings_obj.maintenance_mode = request.POST.get('maintenance_mode') == 'on'
            settings_obj.maintenance_message = request.POST.get('maintenance_message', settings_obj.maintenance_message)
            messages.success(request, 'Maintenance settings updated successfully!')
        
        try:
            settings_obj.save()
            # Clear cache to ensure fresh data on redirect
            from django.core.cache import cache
            cache.delete('site_settings')
        except Exception as e:
            messages.error(request, f'Error saving settings: {str(e)}')
        
        return redirect('dashboard:settings')
    
    # Clear cache before rendering to ensure fresh data
    from django.core.cache import cache
    cache.delete('site_settings')
    settings_obj, _ = SiteSettings.objects.get_or_create(pk=1)
    
    # Get Cloudinary configuration status
    cloudinary_configured = bool(getattr(django_settings, 'CLOUDINARY_STORAGE', None))
    cloudinary_cloud_name = None
    if cloudinary_configured:
        cloudinary_cloud_name = django_settings.CLOUDINARY_STORAGE.get('CLOUD_NAME', '')
    
    # Check for Cloudinary test result in session
    cloudinary_test_result = request.session.pop('cloudinary_test_result', None)
    
    return render(request, 'dashboard/settings.html', {
        'settings': settings_obj,
        'cloudinary_configured': cloudinary_configured,
        'cloudinary_cloud_name': cloudinary_cloud_name,
        'cloudinary_test_result': cloudinary_test_result,
    })


# Promotion Management
@admin_required
def promotion_list(request):
    """List all promotions with optional type filter."""
    from shop.models import Promotion
    promotions = Promotion.objects.all().order_by('-priority', '-created_at')
    
    # Filter by type if specified
    promo_type = request.GET.get('type')
    if promo_type:
        promotions = promotions.filter(promotion_type=promo_type)
    
    # Get promotion type for display
    type_labels = {
        'flash_sale': 'Flash Sales',
        'black_friday': 'Black Friday Deals',
        'weekend_sale': 'Weekend/Friday Sales',
        'clearance': 'Clearance Sale',
        'seasonal': 'Seasonal Promotion',
    }
    
    context = {
        'promotions': promotions,
        'current_type': promo_type,
        'type_label': type_labels.get(promo_type, 'All Promotions'),
    }
    return render(request, 'dashboard/promotions/list.html', context)


@admin_required
def promotion_add(request):
    """Add a new promotion."""
    from shop.models import Promotion, Product, Category
    
    if request.method == 'POST':
        promotion = Promotion(
            name=request.POST.get('name'),
            promotion_type=request.POST.get('promotion_type'),
            description=request.POST.get('description', ''),
            discount_percentage=int(request.POST.get('discount_percentage', 10)),
            start_date=request.POST.get('start_date'),
            end_date=request.POST.get('end_date'),
            is_recurring=request.POST.get('is_recurring') == 'on',
            recurring_days=request.POST.get('recurring_days', ''),
            is_active=request.POST.get('is_active') == 'on',
            show_countdown=request.POST.get('show_countdown') == 'on',
            show_popup=request.POST.get('show_popup') == 'on',
            popup_delay_seconds=int(request.POST.get('popup_delay_seconds', 3)),
            priority=int(request.POST.get('priority', 0)),
            background_color=request.POST.get('background_color', '#EF4444'),
            text_color=request.POST.get('text_color', '#FFFFFF'),
            banner_text=request.POST.get('banner_text', ''),
        )
        if request.FILES.get('banner_image'):
            promotion.banner_image = request.FILES['banner_image']
        promotion.save()
        
        # Add products and categories
        product_ids = request.POST.getlist('products')
        category_ids = request.POST.getlist('categories')
        if product_ids:
            promotion.products.set(product_ids)
        if category_ids:
            promotion.categories.set(category_ids)
        
        messages.success(request, 'Promotion created successfully!')
        return redirect('dashboard:promotion_list')
    
    products = Product.objects.filter(is_active=True).order_by('name')
    categories = Category.objects.filter(is_active=True).order_by('name')
    return render(request, 'dashboard/promotions/form.html', {
        'products': products,
        'categories': categories,
        'promotion_types': Promotion.PROMOTION_TYPES,
    })


@admin_required
def promotion_edit(request, pk):
    """Edit a promotion."""
    from shop.models import Promotion, Product, Category
    
    promotion = get_object_or_404(Promotion, pk=pk)
    
    if request.method == 'POST':
        promotion.name = request.POST.get('name')
        promotion.promotion_type = request.POST.get('promotion_type')
        promotion.description = request.POST.get('description', '')
        promotion.discount_percentage = int(request.POST.get('discount_percentage', 10))
        promotion.start_date = request.POST.get('start_date')
        promotion.end_date = request.POST.get('end_date')
        promotion.is_recurring = request.POST.get('is_recurring') == 'on'
        promotion.recurring_days = request.POST.get('recurring_days', '')
        promotion.is_active = request.POST.get('is_active') == 'on'
        promotion.show_countdown = request.POST.get('show_countdown') == 'on'
        promotion.show_popup = request.POST.get('show_popup') == 'on'
        promotion.popup_delay_seconds = int(request.POST.get('popup_delay_seconds', 3))
        promotion.priority = int(request.POST.get('priority', 0))
        promotion.background_color = request.POST.get('background_color', '#EF4444')
        promotion.text_color = request.POST.get('text_color', '#FFFFFF')
        promotion.banner_text = request.POST.get('banner_text', '')
        
        if request.FILES.get('banner_image'):
            promotion.banner_image = request.FILES['banner_image']
        promotion.save()
        
        # Update products and categories
        product_ids = request.POST.getlist('products')
        category_ids = request.POST.getlist('categories')
        promotion.products.set(product_ids)
        promotion.categories.set(category_ids)
        
        messages.success(request, 'Promotion updated successfully!')
        return redirect('dashboard:promotion_list')
    
    products = Product.objects.filter(is_active=True).order_by('name')
    categories = Category.objects.filter(is_active=True).order_by('name')
    return render(request, 'dashboard/promotions/form.html', {
        'promotion': promotion,
        'products': products,
        'categories': categories,
        'promotion_types': Promotion.PROMOTION_TYPES,
    })


@admin_required
def promotion_delete(request, pk):
    """Delete a promotion."""
    from shop.models import Promotion
    
    promotion = get_object_or_404(Promotion, pk=pk)
    if request.method == 'POST':
        promotion.delete()
        messages.success(request, 'Promotion deleted successfully!')
    return redirect('dashboard:promotion_list')


# Advert Management
@admin_required
def advert_list(request):
    """List all adverts."""
    from shop.models import Advert
    adverts = Advert.objects.all().order_by('-priority', '-created_at')
    return render(request, 'dashboard/adverts/list.html', {'adverts': adverts})


@admin_required
def advert_add(request):
    """Add a new advert."""
    from shop.models import Advert
    
    if request.method == 'POST':
        advert = Advert(
            name=request.POST.get('name'),
            position=request.POST.get('position'),
            size=request.POST.get('size', 'medium'),
            link=request.POST.get('link', ''),
            alt_text=request.POST.get('alt_text', ''),
            show_once_per_session=request.POST.get('show_once_per_session') == 'on',
            popup_delay_seconds=int(request.POST.get('popup_delay_seconds', 5)),
            is_active=request.POST.get('is_active') == 'on',
            priority=int(request.POST.get('priority', 0)),
        )
        
        if request.POST.get('start_date'):
            advert.start_date = request.POST.get('start_date')
        if request.POST.get('end_date'):
            advert.end_date = request.POST.get('end_date')
        
        if request.FILES.get('image'):
            advert.image = request.FILES['image']
        if request.FILES.get('mobile_image'):
            advert.mobile_image = request.FILES['mobile_image']
        
        advert.save()
        messages.success(request, 'Advert created successfully!')
        return redirect('dashboard:advert_list')
    
    return render(request, 'dashboard/adverts/form.html', {
        'position_choices': Advert.POSITION_CHOICES,
        'size_choices': Advert.SIZE_CHOICES,
    })


@admin_required
def advert_edit(request, pk):
    """Edit an advert."""
    from shop.models import Advert
    
    advert = get_object_or_404(Advert, pk=pk)
    
    if request.method == 'POST':
        advert.name = request.POST.get('name')
        advert.position = request.POST.get('position')
        advert.size = request.POST.get('size', 'medium')
        advert.link = request.POST.get('link', '')
        advert.alt_text = request.POST.get('alt_text', '')
        advert.show_once_per_session = request.POST.get('show_once_per_session') == 'on'
        advert.popup_delay_seconds = int(request.POST.get('popup_delay_seconds', 5))
        advert.is_active = request.POST.get('is_active') == 'on'
        advert.priority = int(request.POST.get('priority', 0))
        
        if request.POST.get('start_date'):
            advert.start_date = request.POST.get('start_date')
        else:
            advert.start_date = None
        if request.POST.get('end_date'):
            advert.end_date = request.POST.get('end_date')
        else:
            advert.end_date = None
        
        if request.FILES.get('image'):
            advert.image = request.FILES['image']
        if request.FILES.get('mobile_image'):
            advert.mobile_image = request.FILES['mobile_image']
        
        advert.save()
        messages.success(request, 'Advert updated successfully!')
        return redirect('dashboard:advert_list')
    
    return render(request, 'dashboard/adverts/form.html', {
        'advert': advert,
        'position_choices': Advert.POSITION_CHOICES,
        'size_choices': Advert.SIZE_CHOICES,
    })


@admin_required
def advert_delete(request, pk):
    """Delete an advert."""
    from shop.models import Advert
    
    advert = get_object_or_404(Advert, pk=pk)
    if request.method == 'POST':
        advert.delete()
        messages.success(request, 'Advert deleted successfully!')
    return redirect('dashboard:advert_list')


@admin_required
def analytics(request):
    """Advanced analytics dashboard."""
    from .models import PageView, SiteSettings
    from shop.models import SearchQuery, StockNotification
    from cart.models import AbandonedCart
    from accounts.models import LoyaltyProgram
    
    today = timezone.now().date()
    thirty_days_ago = today - timedelta(days=30)
    seven_days_ago = today - timedelta(days=7)
    
    # Search Analytics
    top_searches = SearchQuery.objects.filter(
        created_at__gte=thirty_days_ago
    ).values('query').annotate(
        count=Count('id'),
        avg_results=Avg('results_count')
    ).order_by('-count')[:15]
    
    zero_result_searches = SearchQuery.objects.filter(
        created_at__gte=thirty_days_ago,
        results_count=0
    ).values('query').annotate(count=Count('id')).order_by('-count')[:10]
    
    total_searches = SearchQuery.objects.filter(created_at__gte=thirty_days_ago).count()
    
    # Abandoned Cart Analytics
    abandoned_carts = AbandonedCart.objects.filter(created_at__gte=thirty_days_ago)
    abandoned_count = abandoned_carts.count()
    recovered_count = abandoned_carts.filter(status='recovered').count()
    recovery_rate = (recovered_count / abandoned_count * 100) if abandoned_count > 0 else 0
    
    # Stock Notifications
    stock_notifications = StockNotification.objects.filter(
        created_at__gte=thirty_days_ago
    ).select_related('product')
    
    products_with_most_notifications = stock_notifications.values(
        'product__name', 'product__id'
    ).annotate(count=Count('id')).order_by('-count')[:10]
    
    # Loyalty Program Stats
    loyalty_stats = {
        'total_members': LoyaltyProgram.objects.count(),
        'points_issued': LoyaltyProgram.objects.aggregate(total=Sum('lifetime_points'))['total'] or 0,
        'by_tier': {
            'bronze': LoyaltyProgram.objects.filter(tier='bronze').count(),
            'silver': LoyaltyProgram.objects.filter(tier='silver').count(),
            'gold': LoyaltyProgram.objects.filter(tier='gold').count(),
            'platinum': LoyaltyProgram.objects.filter(tier='platinum').count(),
        }
    }
    
    # Conversion metrics
    total_orders = Order.objects.filter(created_at__gte=thirty_days_ago).count()
    total_visitors = total_searches  # Approximation
    conversion_rate = (total_orders / total_visitors * 100) if total_visitors > 0 else 0
    
    # Average order value
    avg_order_value = Order.objects.filter(
        payment_status='paid',
        created_at__gte=thirty_days_ago
    ).aggregate(avg=Avg('total'))['avg'] or 0
    
    context = {
        'top_searches': top_searches,
        'zero_result_searches': zero_result_searches,
        'total_searches': total_searches,
        'abandoned_count': abandoned_count,
        'recovered_count': recovered_count,
        'recovery_rate': round(recovery_rate, 1),
        'products_with_most_notifications': products_with_most_notifications,
        'loyalty_stats': loyalty_stats,
        'conversion_rate': round(conversion_rate, 2),
        'avg_order_value': avg_order_value,
        
        # Real-time and PageView-based Analytics
        'realtime_visitors': PageView.get_realtime_visitors(minutes=15),
        'popular_products': PageView.get_popular_products(days=30, limit=10),
        'total_page_views': PageView.objects.filter(timestamp__gte=thirty_days_ago).count(),
        'unique_visitors': PageView.objects.filter(timestamp__gte=thirty_days_ago).values('session_key', 'ip_address').distinct().count(),
    }
    
    return render(request, 'dashboard/analytics.html', context)


@admin_required
@require_POST
def test_email(request):
    """Test email SMTP configuration by sending a test email."""
    from django.core.mail import send_mail
    from django.conf import settings as django_settings
    
    email = request.POST.get('email', '')
    
    if not email:
        return JsonResponse({'success': False, 'message': 'Please provide an email address'})
    
    try:
        site_settings = SiteSettings.get_settings()
        
        send_mail(
            subject=f'Test Email from {site_settings.site_name}',
            message=f'This is a test email from {site_settings.site_name}. If you received this, your email configuration is working correctly!',
            from_email=django_settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
            fail_silently=False,
        )
        
        return JsonResponse({
            'success': True, 
            'message': f'Test email sent successfully to {email}!'
        })
    except Exception as e:
        return JsonResponse({
            'success': False, 
            'message': f'Failed to send email: {str(e)}'
        })


@admin_required
@require_POST
def test_paystack(request):
    """Test Paystack API configuration by making a simple API call."""
    import requests
    from django.conf import settings as django_settings
    
    try:
        secret_key = getattr(django_settings, 'PAYSTACK_SECRET_KEY', None)
        
        if not secret_key:
            return JsonResponse({
                'success': False,
                'message': 'Paystack secret key is not configured',
                'details': 'Add PAYSTACK_SECRET_KEY to your environment variables or settings.py'
            })
        
        # Test the API by fetching the balance (simple authenticated request)
        headers = {
            'Authorization': f'Bearer {secret_key}',
            'Content-Type': 'application/json'
        }
        
        response = requests.get(
            'https://api.paystack.co/balance',
            headers=headers,
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            if data.get('status'):
                # Successfully connected
                balance_data = data.get('data', [])
                if balance_data:
                    currency = balance_data[0].get('currency', 'NGN')
                    balance = balance_data[0].get('balance', 0) / 100  # Convert from kobo
                    return JsonResponse({
                        'success': True,
                        'message': 'Paystack connection successful!',
                        'details': f'Account balance: {currency} {balance:,.2f}'
                    })
                return JsonResponse({
                    'success': True,
                    'message': 'Paystack connection successful!',
                    'details': 'API keys are valid and working correctly.'
                })
        elif response.status_code == 401:
            return JsonResponse({
                'success': False,
                'message': 'Invalid API key',
                'details': 'Please check your PAYSTACK_SECRET_KEY configuration.'
            })
        else:
            return JsonResponse({
                'success': False,
                'message': f'Paystack API returned status {response.status_code}',
                'details': response.text[:200] if response.text else ''
            })
            
    except requests.Timeout:
        return JsonResponse({
            'success': False,
            'message': 'Connection timeout',
            'details': 'Could not connect to Paystack API. Please try again.'
        })
    except requests.RequestException as e:
        return JsonResponse({
            'success': False,
            'message': 'Connection error',
            'details': str(e)
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error: {str(e)}'
        })


# Homepage Section Management (Jumia-style sections)
@admin_required
def homepage_section_list(request):
    """List all homepage sections."""
    sections = HomepageSection.objects.all().order_by('order', 'created_at')
    return render(request, 'dashboard/sections/list.html', {'sections': sections})


@admin_required
def homepage_section_add(request):
    """Add new homepage section."""
    categories = Category.objects.filter(is_active=True)
    brands = Brand.objects.filter(is_active=True)
    products = Product.objects.filter(is_active=True).order_by('name')[:100]
    
    if request.method == 'POST':
        section = HomepageSection.objects.create(
            name=request.POST.get('name'),
            section_type=request.POST.get('section_type', 'custom'),
            subtitle=request.POST.get('subtitle', ''),
            display_style=request.POST.get('display_style', 'grid'),
            background_style=request.POST.get('background_style', 'white'),
            custom_bg_color=request.POST.get('custom_bg_color', ''),
            icon_svg=request.POST.get('icon_svg', ''),
            icon_bg_color=request.POST.get('icon_bg_color', 'bg-brand-amber'),
            auto_populate=request.POST.get('auto_populate') == 'on',
            auto_criteria=request.POST.get('auto_criteria', ''),
            products_limit=int(request.POST.get('products_limit', 12)),
            show_view_all=request.POST.get('show_view_all') == 'on',
            view_all_link=request.POST.get('view_all_link', ''),
            banner_link=request.POST.get('banner_link', ''),
            banner_position=request.POST.get('banner_position', 'left'),
            show_countdown=request.POST.get('show_countdown') == 'on',
            is_active=request.POST.get('is_active') == 'on',
            order=int(request.POST.get('order', 0)),
        )
        
        # Handle countdown date
        countdown_date = request.POST.get('countdown_end_date')
        if countdown_date:
            section.countdown_end_date = countdown_date
        
        # Handle date scheduling
        start_date = request.POST.get('start_date')
        end_date = request.POST.get('end_date')
        if start_date:
            section.start_date = start_date
        if end_date:
            section.end_date = end_date
        
        # Handle banner images
        if request.FILES.get('banner_image'):
            section.banner_image = request.FILES['banner_image']
        if request.FILES.get('banner_mobile_image'):
            section.banner_mobile_image = request.FILES['banner_mobile_image']
        
        section.save()
        
        # Handle many-to-many relationships
        product_ids = request.POST.getlist('products')
        if product_ids:
            section.products.set(product_ids)
        
        category_ids = request.POST.getlist('categories')
        if category_ids:
            section.categories.set(category_ids)
        
        brand_ids = request.POST.getlist('brands')
        if brand_ids:
            section.brands.set(brand_ids)
        
        messages.success(request, f'Section "{section.name}" created successfully')
        return redirect('dashboard:homepage_section_list')
    
    context = {
        'categories': categories,
        'brands': brands,
        'products': products,
        'section_types': HomepageSection.SECTION_TYPES,
        'display_styles': HomepageSection.DISPLAY_STYLES,
        'background_styles': HomepageSection.BACKGROUND_STYLES,
    }
    return render(request, 'dashboard/sections/form.html', context)


@admin_required
def homepage_section_edit(request, pk):
    """Edit homepage section."""
    section = get_object_or_404(HomepageSection, pk=pk)
    categories = Category.objects.filter(is_active=True)
    brands = Brand.objects.filter(is_active=True)
    products = Product.objects.filter(is_active=True).order_by('name')[:100]
    
    if request.method == 'POST':
        section.name = request.POST.get('name', section.name)
        section.section_type = request.POST.get('section_type', section.section_type)
        section.subtitle = request.POST.get('subtitle', '')
        section.display_style = request.POST.get('display_style', section.display_style)
        section.background_style = request.POST.get('background_style', section.background_style)
        section.custom_bg_color = request.POST.get('custom_bg_color', '')
        section.icon_svg = request.POST.get('icon_svg', '')
        section.icon_bg_color = request.POST.get('icon_bg_color', 'bg-brand-amber')
        section.auto_populate = request.POST.get('auto_populate') == 'on'
        section.auto_criteria = request.POST.get('auto_criteria', '')
        section.products_limit = int(request.POST.get('products_limit', 12))
        section.show_view_all = request.POST.get('show_view_all') == 'on'
        section.view_all_link = request.POST.get('view_all_link', '')
        section.banner_link = request.POST.get('banner_link', '')
        section.banner_position = request.POST.get('banner_position', 'left')
        section.show_countdown = request.POST.get('show_countdown') == 'on'
        section.is_active = request.POST.get('is_active') == 'on'
        section.order = int(request.POST.get('order', 0))
        
        # Handle countdown date
        countdown_date = request.POST.get('countdown_end_date')
        section.countdown_end_date = countdown_date if countdown_date else None
        
        # Handle date scheduling
        start_date = request.POST.get('start_date')
        end_date = request.POST.get('end_date')
        section.start_date = start_date if start_date else None
        section.end_date = end_date if end_date else None
        
        # Handle banner images
        if request.FILES.get('banner_image'):
            section.banner_image = request.FILES['banner_image']
        if request.FILES.get('banner_mobile_image'):
            section.banner_mobile_image = request.FILES['banner_mobile_image']
        
        section.save()
        
        # Handle many-to-many relationships
        product_ids = request.POST.getlist('products')
        section.products.set(product_ids)
        
        category_ids = request.POST.getlist('categories')
        section.categories.set(category_ids)
        
        brand_ids = request.POST.getlist('brands')
        section.brands.set(brand_ids)
        
        messages.success(request, f'Section "{section.name}" updated successfully')
        return redirect('dashboard:homepage_section_list')
    
    context = {
        'section': section,
        'categories': categories,
        'brands': brands,
        'products': products,
        'section_types': HomepageSection.SECTION_TYPES,
        'display_styles': HomepageSection.DISPLAY_STYLES,
        'background_styles': HomepageSection.BACKGROUND_STYLES,
    }
    return render(request, 'dashboard/sections/form.html', context)


@admin_required
@require_POST
def homepage_section_delete(request, pk):
    """Delete homepage section."""
    section = get_object_or_404(HomepageSection, pk=pk)
    name = section.name
    section.delete()
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'message': f'Section "{name}" deleted'})
    
    messages.success(request, f'Section "{name}" deleted')
    return redirect('dashboard:homepage_section_list')


@admin_required
@require_POST
def homepage_section_reorder(request):
    """Reorder homepage sections via AJAX."""
    try:
        order_data = json.loads(request.body)
        for item in order_data:
            HomepageSection.objects.filter(pk=item['id']).update(order=item['order'])
        return JsonResponse({'success': True})
    except Exception as e:
        return JsonResponse({'success': False, 'message': str(e)})


# SEO Content Management
@admin_required
def seo_content_list(request):
    """List all SEO content."""
    contents = SEOContent.objects.all()
    return render(request, 'dashboard/seo/list.html', {'contents': contents})


@admin_required
def seo_content_edit(request, page):
    """Edit SEO content for a page."""
    content, created = SEOContent.objects.get_or_create(page=page)
    
    if request.method == 'POST':
        content.title = request.POST.get('title', '')
        content.content = request.POST.get('content', '')
        content.meta_keywords = request.POST.get('meta_keywords', '')
        content.show_expanded = request.POST.get('show_expanded') == 'on'
        content.max_height_collapsed = int(request.POST.get('max_height_collapsed', 200))
        content.is_active = request.POST.get('is_active') == 'on'
        content.save()
        
        messages.success(request, f'SEO content for {content.get_page_display()} updated')
        return redirect('dashboard:seo_content_list')
    
    return render(request, 'dashboard/seo/form.html', {'content': content})


# Delivery Zone Management
@admin_required
def delivery_zone_list(request):
    """List all delivery zones with their pricing."""
    zones = DeliveryZone.objects.select_related('region').all().order_by('region', 'order', 'name')
    
    # Get pricing info for each zone
    zone_data = []
    for zone in zones:
        zone_prices = ZoneDeliveryPrice.objects.filter(zone=zone, is_active=True).select_related('category')
        zone_data.append({
            'zone': zone,
            'prices': zone_prices,
            'has_prices': zone_prices.exists()
        })
    
    return render(request, 'dashboard/delivery/list.html', {'zone_data': zone_data})


@admin_required
def delivery_zone_add(request):
    """Add new delivery zone with category-based pricing."""
    regions = DeliveryRegion.objects.filter(is_active=True)
    categories = DeliveryCategory.objects.all().order_by('category_type')
    
    if request.method == 'POST':
        try:
            zone = DeliveryZone.objects.create(
                name=request.POST.get('name'),
                region_id=request.POST.get('region'),
                standard_min_days=int(request.POST.get('standard_min_days', 3)),
                standard_max_days=int(request.POST.get('standard_max_days', 7)),
                standard_cost=request.POST.get('standard_cost', 20),
                express_available=request.POST.get('express_available') == 'on',
                express_min_days=int(request.POST.get('express_min_days', 1)),
                express_max_days=int(request.POST.get('express_max_days', 2)),
                express_cost=request.POST.get('express_cost', 50),
                free_delivery_enabled=request.POST.get('free_delivery_enabled') == 'on',
                free_delivery_min_amount=request.POST.get('free_delivery_min_amount') or None,
                has_pickup_stations=request.POST.get('has_pickup_stations') == 'on',
                pickup_station_count=int(request.POST.get('pickup_station_count', 0)),
                is_active=request.POST.get('is_active') == 'on',
                order=int(request.POST.get('order', 0)),
            )
            
            # Create category-based pricing
            for category in categories:
                cost_key = f'price_{category.category_type}'
                cost = request.POST.get(cost_key)
                
                if cost:
                    ZoneDeliveryPrice.objects.create(
                        zone=zone,
                        category=category,
                        standard_cost=Decimal(cost),
                        express_cost=request.POST.get(f'express_price_{category.category_type}') or None,
                        is_active=True
                    )
            
            messages.success(request, f'Delivery zone "{zone.name}" created with pricing')
            return redirect('dashboard:delivery_zone_list')
        except Exception as e:
            messages.error(request, f'Error creating zone: {str(e)}')
    
    return render(request, 'dashboard/delivery/form.html', {
        'regions': regions,
        'categories': categories,
    })


@admin_required
def delivery_zone_edit(request, pk):
    """Edit delivery zone and category-based pricing."""
    zone = get_object_or_404(DeliveryZone, pk=pk)
    regions = DeliveryRegion.objects.filter(is_active=True)
    categories = DeliveryCategory.objects.all().order_by('category_type')
    
    # Get current prices
    prices_list = list(ZoneDeliveryPrice.objects.filter(zone=zone).select_related('category'))
    current_prices = {
        price.category.category_type: {
            'standard_cost': float(price.standard_cost) if price.standard_cost else '',
            'express_cost': float(price.express_cost) if price.express_cost else ''
        }
        for price in prices_list
    }
    
    if request.method == 'POST':
        try:
            zone.name = request.POST.get('name', zone.name)
            zone.region_id = request.POST.get('region', zone.region_id)
            zone.standard_min_days = int(request.POST.get('standard_min_days', 3))
            zone.standard_max_days = int(request.POST.get('standard_max_days', 7))
            zone.standard_cost = request.POST.get('standard_cost', 20)
            zone.express_available = request.POST.get('express_available') == 'on'
            zone.express_min_days = int(request.POST.get('express_min_days', 1))
            zone.express_max_days = int(request.POST.get('express_max_days', 2))
            zone.express_cost = request.POST.get('express_cost', 50)
            zone.free_delivery_enabled = request.POST.get('free_delivery_enabled') == 'on'
            zone.free_delivery_min_amount = request.POST.get('free_delivery_min_amount') or None
            zone.has_pickup_stations = request.POST.get('has_pickup_stations') == 'on'
            zone.pickup_station_count = int(request.POST.get('pickup_station_count', 0))
            zone.is_active = request.POST.get('is_active') == 'on'
            zone.order = int(request.POST.get('order', 0))
            zone.save()
            
            # Update category-based pricing
            for category in categories:
                cost_key = f'price_{category.category_type}'
                cost = request.POST.get(cost_key)
                express_key = f'express_price_{category.category_type}'
                express_cost = request.POST.get(express_key)
                
                if cost:
                    price_obj, created = ZoneDeliveryPrice.objects.update_or_create(
                        zone=zone,
                        category=category,
                        defaults={
                            'standard_cost': Decimal(cost),
                            'express_cost': Decimal(express_cost) if express_cost else None,
                            'is_active': True
                        }
                    )
            
            messages.success(request, f'Delivery zone "{zone.name}" updated')
            return redirect('dashboard:delivery_zone_list')
        except Exception as e:
            messages.error(request, f'Error updating zone: {str(e)}')
    
    return render(request, 'dashboard/delivery/form.html', {
        'zone': zone,
        'regions': regions,
        'categories': categories,
        'current_prices': current_prices,
    })


@admin_required
@require_POST
def delivery_zone_delete(request, pk):
    """Delete delivery zone."""
    zone = get_object_or_404(DeliveryZone, pk=pk)
    name = zone.name
    
    try:
        # Delete associated prices
        ZoneDeliveryPrice.objects.filter(zone=zone).delete()
        # Delete zone
        zone.delete()
        messages.success(request, f'Delivery zone "{name}" and its pricing deleted')
    except Exception as e:
        messages.error(request, f'Error deleting zone: {str(e)}')
    
    return redirect('dashboard:delivery_zone_list')


# ============================================================================
# BACKUP & RESTORE
# ============================================================================

@admin_required
def backup_list(request):
    """List all database backups."""
    from .backup_utils import BackupManager
    
    backups = BackupManager.list_backups()
    stats = BackupManager.get_backup_stats()
    
    context = {
        'backups': backups,
        'stats': stats,
    }
    return render(request, 'dashboard/backup/list.html', context)


@admin_required
@require_POST
def backup_create(request):
    """Create a new database backup."""
    from .backup_utils import BackupManager
    import json
    from django.http import HttpResponse
    
    backup_name = request.POST.get('backup_name', '').strip()
    download = request.POST.get('download') == 'true'
    
    try:
        # Create backup
        backup_data = BackupManager.create_backup(backup_name)
        
        if download:
            # Return as downloadable file
            response = HttpResponse(
                json.dumps(backup_data, indent=2),
                content_type='application/json'
            )
            filename = f"{backup_data['metadata']['backup_name']}.json"
            response['Content-Disposition'] = f'attachment; filename="{filename}"'
            return response
        else:
            # Save to server
            filepath = BackupManager.save_backup_to_file(backup_data)
            messages.success(
                request,
                f'Backup created successfully! {backup_data["metadata"]["total_objects"]} objects backed up.'
            )
            return redirect('dashboard:backup_list')
            
    except Exception as e:
        messages.error(request, f'Backup failed: {str(e)}')
        return redirect('dashboard:backup_list')


@admin_required
@require_POST
def backup_restore(request, filename):
    """Restore database from a backup file."""
    from .backup_utils import BackupManager
    import os
    
    clear_existing = request.POST.get('clear_existing') == 'true'
    
    try:
        backup_dir = os.path.join(django_settings.BASE_DIR, 'backups')
        filepath = os.path.join(backup_dir, filename)
        
        if not os.path.exists(filepath):
            messages.error(request, 'Backup file not found')
            return redirect('dashboard:backup_list')
        
        # Restore backup
        stats = BackupManager.restore_backup(filepath, clear_existing)
        
        if stats['errors']:
            messages.warning(
                request,
                f'Restore completed with errors. {stats["total_restored"]} objects restored. Check logs for details.'
            )
        else:
            messages.success(
                request,
                f'Backup restored successfully! {stats["total_restored"]} objects restored from {stats["models_restored"]} models.'
            )
        
        return redirect('dashboard:backup_list')
        
    except Exception as e:
        messages.error(request, f'Restore failed: {str(e)}')
        return redirect('dashboard:backup_list')


@admin_required
@require_POST
def backup_delete(request, filename):
    """Delete a backup file."""
    from .backup_utils import BackupManager
    
    try:
        if BackupManager.delete_backup(filename):
            messages.success(request, f'Backup "{filename}" deleted successfully')
        else:
            messages.error(request, 'Backup file not found')
    except Exception as e:
        messages.error(request, f'Delete failed: {str(e)}')
    
    return redirect('dashboard:backup_list')


@admin_required
def backup_download(request, filename):
    """Download a backup file."""
    import os
    from django.http import FileResponse, Http404
    
    backup_dir = os.path.join(django_settings.BASE_DIR, 'backups')
    filepath = os.path.join(backup_dir, filename)
    
    if not os.path.exists(filepath):
        raise Http404('Backup file not found')
    
    response = FileResponse(open(filepath, 'rb'), content_type='application/json')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


@admin_required
@require_POST
def backup_upload(request):
    """Upload a backup file for restoration."""
    import os
    
    if 'backup_file' not in request.FILES:
        messages.error(request, 'No file uploaded')
        return redirect('dashboard:backup_list')
    
    uploaded_file = request.FILES['backup_file']
    
    # Validate file extension
    if not uploaded_file.name.endswith('.json'):
        messages.error(request, 'Invalid file type. Please upload a JSON backup file.')
        return redirect('dashboard:backup_list')
    
    try:
        # Create backups directory if it doesn't exist
        backup_dir = os.path.join(django_settings.BASE_DIR, 'backups')
        os.makedirs(backup_dir, exist_ok=True)
        
        # Save uploaded file
        filepath = os.path.join(backup_dir, uploaded_file.name)
        
        # Check if file already exists
        if os.path.exists(filepath):
            messages.warning(request, f'Backup "{uploaded_file.name}" already exists and was replaced')
        
        with open(filepath, 'wb+') as destination:
            for chunk in uploaded_file.chunks():
                destination.write(chunk)
        
        messages.success(request, f'Backup "{uploaded_file.name}" uploaded successfully. You can now restore it.')
        
    except Exception as e:
        messages.error(request, f'Upload failed: {str(e)}')
    
    return redirect('dashboard:backup_list')


# ============================================================================
# OUT OF STOCK MANAGEMENT
# ============================================================================

@admin_required
def out_of_stock_list(request):
    """List all out of stock products."""
    from shop.models import Product, ProductVariation
    from django.db.models import Q
    
    # Get products with no stock OR products with out-of-stock variations
    out_of_stock_product_ids = list(
        Product.objects.filter(
            is_active=True,
            track_inventory=True,
            stock=0
        ).values_list('id', flat=True)
    )
    
    variation_product_ids = list(
        Product.objects.filter(
            is_active=True,
            variations__stock=0
        ).values_list('id', flat=True)
    )
    
    # Combine IDs
    all_ids = set(out_of_stock_product_ids + variation_product_ids)
    
    # Get all out of stock products
    all_out_of_stock = Product.objects.filter(
        id__in=all_ids
    ).select_related('category').order_by('name')
    
    # Get all out of stock variations
    out_of_stock_variations = ProductVariation.objects.filter(
        is_active=True,
        stock=0
    ).select_related('product', 'product__category').order_by('product__name')
    
    # Get low stock products (less than 5)
    low_stock_products = Product.objects.filter(
        is_active=True,
        track_inventory=True,
        stock__gt=0,
        stock__lt=5
    ).select_related('category').order_by('stock', 'name')
    
    context = {
        'out_of_stock_products': all_out_of_stock,
        'out_of_stock_variations': out_of_stock_variations,
        'low_stock_products': low_stock_products,
        'total_out_of_stock': all_out_of_stock.count() + out_of_stock_variations.count(),
        'total_low_stock': low_stock_products.count(),
    }
    return render(request, 'dashboard/inventory/out_of_stock.html', context)


@admin_required
@require_POST
def restock_product(request, pk):
    """Quick restock a product."""
    product = get_object_or_404(Product, pk=pk)
    quantity = int(request.POST.get('quantity', 0))
    
    if quantity > 0:
        product.stock += quantity
        product.save()
        messages.success(request, f'Added {quantity} units to "{product.name}". New stock: {product.stock}')
    else:
        messages.error(request, 'Please enter a valid quantity')
    
    return redirect('dashboard:out_of_stock_list')


@admin_required
@require_POST
def restock_variation(request, pk):
    """Quick restock a product variation."""
    from shop.models import ProductVariation
    
    variation = get_object_or_404(ProductVariation, pk=pk)
    quantity = int(request.POST.get('quantity', 0))
    
    if quantity > 0:
        variation.stock += quantity
        variation.save()
        messages.success(
            request,
            f'Added {quantity} units to "{variation.product.name} - {variation.size or variation.color}". New stock: {variation.stock}'
        )
    else:
        messages.error(request, 'Please enter a valid quantity')
    
    return redirect('dashboard:out_of_stock_list')


@admin_required
def cloudinary_debug(request):
    """Debug view to check Cloudinary configuration status."""
    import cloudinary
    
    debug_info = {
        'CLOUDINARY_URL_SET': bool(django_settings.CLOUDINARY_URL) if hasattr(django_settings, 'CLOUDINARY_URL') else False,
        'CLOUDINARY_URL_LENGTH': len(django_settings.CLOUDINARY_URL) if hasattr(django_settings, 'CLOUDINARY_URL') and django_settings.CLOUDINARY_URL else 0,
        'STORAGES_DEFAULT': getattr(django_settings, 'STORAGES', {}).get('default', 'NOT SET'),
        'CLOUDINARY_STORAGE': getattr(django_settings, 'CLOUDINARY_STORAGE', 'NOT SET'),
        'MEDIA_URL': getattr(django_settings, 'MEDIA_URL', 'NOT SET'),
        'MEDIA_ROOT': str(getattr(django_settings, 'MEDIA_ROOT', 'NOT SET')),
    }
    
    # Check cloudinary library config
    try:
        cloudinary_config = cloudinary.config()
        debug_info['CLOUDINARY_LIB_CLOUD_NAME'] = cloudinary_config.cloud_name or 'NOT SET'
        debug_info['CLOUDINARY_LIB_API_KEY'] = (cloudinary_config.api_key[:4] + '...') if cloudinary_config.api_key else 'NOT SET'
        debug_info['CLOUDINARY_LIB_API_SECRET'] = (cloudinary_config.api_secret[:4] + '...') if cloudinary_config.api_secret else 'NOT SET'
        debug_info['CLOUDINARY_LIB_SECURE'] = cloudinary_config.secure
    except Exception as e:
        debug_info['CLOUDINARY_LIB_ERROR'] = str(e)
    
    # Test upload capability
    test_result = None
    if request.method == 'POST' and request.FILES.get('test_image'):
        uploaded_file = request.FILES['test_image']
        logger.info(f"[CLOUDINARY_DEBUG] Test upload - File: {uploaded_file.name}, Size: {uploaded_file.size}")
        
        try:
            # Try direct cloudinary upload
            import cloudinary.uploader
            result = cloudinary.uploader.upload(
                uploaded_file,
                folder='debug_test',
                resource_type='image'
            )
            test_result = {
                'success': True,
                'url': result.get('secure_url'),
                'public_id': result.get('public_id'),
            }
            logger.info(f"[CLOUDINARY_DEBUG] Test upload SUCCESS: {result.get('secure_url')}")
        except Exception as e:
            test_result = {
                'success': False,
                'error': str(e),
                'traceback': traceback.format_exc(),
            }
            logger.error(f"[CLOUDINARY_DEBUG] Test upload FAILED: {str(e)}")
            logger.error(f"[CLOUDINARY_DEBUG] Traceback: {traceback.format_exc()}")
    
    return render(request, 'dashboard/cloudinary_debug.html', {
        'debug_info': debug_info,
        'test_result': test_result,
    })


@admin_required
@require_POST
def test_cloudinary(request):
    """Test Cloudinary upload from settings page."""
    if not request.FILES.get('test_image'):
        messages.error(request, 'Please select an image to upload')
        return redirect('dashboard:settings')
    
    uploaded_file = request.FILES['test_image']
    logger.info(f"[CLOUDINARY_TEST] File received: {uploaded_file.name}, size: {uploaded_file.size}")
    
    try:
        import cloudinary.uploader
        
        # Check if Cloudinary is configured
        if not getattr(django_settings, 'CLOUDINARY_STORAGE', None):
            request.session['cloudinary_test_result'] = {
                'success': False,
                'error': 'Cloudinary is not configured. Please set CLOUDINARY_URL environment variable.'
            }
            return redirect('dashboard:settings')
        
        # Try direct upload
        result = cloudinary.uploader.upload(
            uploaded_file,
            folder='test_uploads',
            resource_type='image'
        )
        
        logger.info(f"[CLOUDINARY_TEST] Upload SUCCESS: {result.get('secure_url')}")
        
        request.session['cloudinary_test_result'] = {
            'success': True,
            'url': result.get('secure_url'),
            'public_id': result.get('public_id'),
        }
        messages.success(request, 'Image uploaded to Cloudinary successfully!')
        
    except Exception as e:
        logger.error(f"[CLOUDINARY_TEST] Upload FAILED: {str(e)}")
        logger.error(f"[CLOUDINARY_TEST] Traceback: {traceback.format_exc()}")
        
        request.session['cloudinary_test_result'] = {
            'success': False,
            'error': str(e),
        }
        messages.error(request, f'Cloudinary upload failed: {str(e)}')
    
    return redirect('dashboard:settings')
