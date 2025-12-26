from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.mixins import UserPassesTestMixin
from django.http import JsonResponse, HttpResponseBadRequest
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q, Count
from django.utils.decorators import method_decorator
import logging
import threading


def is_staff(user):
    """Check if user is staff."""
    return user.is_staff


@login_required
@user_passes_test(is_staff)
def dashboard(request):
    """Main dashboard view."""
    from .models import SupplierProduct, MonitorLog, MonitorSettings
    from shop.models import Product
    
    settings = MonitorSettings.get_settings()
    
    # Get filters
    supplier_filter = request.GET.get('supplier', '')
    status_filter = request.GET.get('status', '')
    search = request.GET.get('search', '')
    
    # Build queryset
    queryset = SupplierProduct.objects.select_related('product').all()
    
    if supplier_filter:
        queryset = queryset.filter(supplier=supplier_filter)
    
    if status_filter == 'found':
        queryset = queryset.filter(
            matched_supplier_name__isnull=False,
            fuzzy_match_score__gte=90
        )
    elif status_filter == 'not_found':
        queryset = queryset.filter(
            Q(matched_supplier_name__isnull=True) | Q(fuzzy_match_score__lt=90)
        )
    
    if search:
        queryset = queryset.filter(
            Q(product__name__icontains=search) |
            Q(product__sku__icontains=search) |
            Q(search_name__icontains=search) |
            Q(matched_supplier_name__icontains=search)
        )
    
    # Order by last checked
    queryset = queryset.order_by('-last_checked_at', '-updated_at')
    
    # Paginate
    paginator = Paginator(queryset, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Get recent logs
    recent_logs = MonitorLog.objects.select_related(
        'supplier_product',
        'supplier_product__product'
    ).order_by('-changed_at')[:10]
    
    # Calculate statistics
    stats = {
        'total_products': queryset.count(),
        'active_products': queryset.filter(is_active=True).count(),
        'found_products': queryset.filter(
            matched_supplier_name__isnull=False,
            fuzzy_match_score__gte=90
        ).count(),
        'not_found_products': queryset.filter(
            Q(matched_supplier_name__isnull=True) | Q(fuzzy_match_score__lt=90)
        ).count(),
        'jumia_products': queryset.filter(supplier='jumia').count(),
        'temu_products': queryset.filter(supplier='temu').count(),
    }
    
    context = {
        'page_obj': page_obj,
        'settings': settings,
        'recent_logs': recent_logs,
        'stats': stats,
        'supplier_filter': supplier_filter,
        'status_filter': status_filter,
        'search': search,
    }
    
    return render(request, 'product_monitor/dashboard.html', context)


@login_required
@user_passes_test(is_staff)
def settings_view(request):
    """Monitoring settings view."""
    from .models import MonitorSettings
    
    settings = MonitorSettings.get_settings()
    
    if request.method == 'POST':
        # Update settings
        settings.email_enabled = 'email_enabled' in request.POST
        settings.email_interval_days = int(request.POST.get('email_interval_days', 7))
        settings.email_recipients = request.POST.get('email_recipients', '')
        settings.auto_run_enabled = 'auto_run_enabled' in request.POST
        settings.check_interval_hours = int(request.POST.get('check_interval_hours', 12))
        settings.fuzzy_match_threshold = int(request.POST.get('fuzzy_match_threshold', 90))
        settings.rate_limit_delay = float(request.POST.get('rate_limit_delay', 1.0))
        
        settings.save()
        
        messages.success(request, 'Settings updated successfully!')
        return redirect('product_monitor:settings')
    
    context = {
        'settings': settings,
    }
    
    return render(request, 'product_monitor/settings.html', context)


@login_required
@user_passes_test(is_staff)
def run_monitor_now(request):
    """Run monitoring immediately in background thread."""
    from .engine import MonitoringEngine
    
    if request.method == 'POST':
        # Start monitoring in background thread
        def run_monitoring_bg():
            engine = MonitoringEngine()
            engine.run_monitoring(force_run=True)
        
        thread = threading.Thread(target=run_monitoring_bg, daemon=True)
        thread.start()
        
        # Return immediately with success response
        results = {
            'success': True,
            'message': 'Monitoring started in background...',
            'background': True
        }
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse(results)
        else:
            messages.info(request, 'Monitoring started in background. Progress will be shown on the dashboard.')
            return redirect('dashboard:home')
    
    return HttpResponseBadRequest('Invalid request method')


@login_required
@user_passes_test(is_staff)
def add_product(request):
    """Add a product to monitoring."""
    from .models import SupplierProduct
    from .engine import add_product_to_monitoring
    from shop.models import Product
    
    if request.method == 'POST':
        product_id = request.POST.get('product_id')
        supplier = request.POST.get('supplier', 'jumia')
        search_name = request.POST.get('search_name', '')
        
        if not product_id:
            return HttpResponseBadRequest('Product ID is required')
        
        try:
            product = Product.objects.get(id=product_id)
            supplier_product = add_product_to_monitoring(
                product=product,
                supplier=supplier,
                search_name=search_name or product.name
            )
            
            messages.success(
                request,
                f'Added "{product.name}" to monitoring from {supplier_product.get_supplier_display()}'
            )
            
        except Product.DoesNotExist:
            messages.error(request, 'Product not found')
        
        return redirect('dashboard:home')
    
    # Get products not yet monitored for the selected supplier
    supplier = request.GET.get('supplier', 'jumia')
    monitored_products = SupplierProduct.objects.filter(
        supplier=supplier
    ).values_list('product_id', flat=True)
    
    available_products = Product.objects.filter(
        is_active=True
    ).exclude(
        id__in=monitored_products
    ).order_by('name')[:50]  # Limit to first 50
    
    context = {
        'available_products': available_products,
        'supplier': supplier,
    }
    
    return render(request, 'product_monitor/add_product.html', context)


@login_required
@user_passes_test(is_staff)
def toggle_product(request, pk):
    """Toggle monitoring for a product."""
    from .models import SupplierProduct
    
    supplier_product = get_object_or_404(SupplierProduct, pk=pk)
    supplier_product.is_active = not supplier_product.is_active
    supplier_product.save()
    
    status = 'enabled' if supplier_product.is_active else 'disabled'
    messages.success(
        request,
        f'Monitoring {status} for "{supplier_product.product.name}"'
    )
    
    return redirect('dashboard:home')


@login_required
@user_passes_test(is_staff)
def remove_product(request, pk):
    """Remove a product from monitoring."""
    from .models import SupplierProduct
    
    supplier_product = get_object_or_404(SupplierProduct, pk=pk)
    product_name = supplier_product.product.name
    supplier_product.delete()
    
    messages.success(
        request,
        f'Removed "{product_name}" from monitoring'
    )
    
    return redirect('dashboard:home')


@login_required
@user_passes_test(is_staff)
def product_logs(request, pk):
    """View logs for a specific product."""
    from .models import SupplierProduct, MonitorLog
    
    supplier_product = get_object_or_404(SupplierProduct, pk=pk)
    
    # Get logs for this product
    logs = MonitorLog.objects.filter(
        supplier_product=supplier_product
    ).order_by('-changed_at')
    
    # Paginate
    paginator = Paginator(logs, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'supplier_product': supplier_product,
        'page_obj': page_obj,
    }
    
    return render(request, 'product_monitor/product_logs.html', context)


@login_required
@user_passes_test(is_staff)
def search_products(request):
    """AJAX endpoint to search products."""
    from .models import SupplierProduct
    from shop.models import Product
    
    query = request.GET.get('q', '')
    supplier = request.GET.get('supplier', 'jumia')
    
    if len(query) < 2:
        return JsonResponse({'products': []})
    
    # Get products not yet monitored for this supplier
    monitored_products = SupplierProduct.objects.filter(
        supplier=supplier
    ).values_list('product_id', flat=True)
    
    products = Product.objects.filter(
        Q(name__icontains=query),
        is_active=True
    ).exclude(
        id__in=monitored_products
    ).values('id', 'name', 'sku', 'price')[:10]
    
    return JsonResponse({'products': list(products)})


@login_required
@user_passes_test(is_staff)
def sync_all_products(request):
    """Sync all products from the database to monitoring."""
    from .models import SupplierProduct, MonitorSettings
    from shop.models import Product
    
    if request.method == 'POST':
        supplier = request.POST.get('supplier', 'jumia')
        
        # Get all active products
        products = Product.objects.filter(is_active=True)
        
        # Get already monitored products for this supplier
        monitored_products = SupplierProduct.objects.filter(
            supplier=supplier
        ).values_list('product_id', flat=True)
        
        # Create monitoring entries for missing products
        created_count = 0
        for product in products:
            if product.id not in monitored_products:
                SupplierProduct.objects.create(
                    product=product,
                    supplier=supplier,
                    search_name=product.name
                )
                created_count += 1
        
        # Update settings
        settings = MonitorSettings.get_settings()
        settings.total_products_monitored = SupplierProduct.objects.filter(is_active=True).count()
        settings.save()
        
        messages.success(request, f'Successfully added {created_count} products to monitoring from {supplier.title()}')
        return redirect('dashboard:home')
    
    # GET request - show sync form
    return render(request, 'product_monitor/sync_products.html')


@login_required
@user_passes_test(is_staff)
def run_selected_monitoring(request):
    """Run monitoring for selected products only."""
    from .engine import MonitoringEngine
    
    if request.method == 'POST':
        product_ids = request.POST.getlist('product_ids')
        
        if not product_ids:
            messages.error(request, 'No products selected')
            return redirect('dashboard:home')
        
        # Convert to integers
        product_ids = [int(pid) for pid in product_ids]
        
        # Start monitoring in background thread
        def run_monitoring_bg():
            engine = MonitoringEngine()
            engine.run_monitoring(force_run=True, product_ids=product_ids)
        
        thread = threading.Thread(target=run_monitoring_bg, daemon=True)
        thread.start()
        
        # Return immediately with success response
        results = {
            'success': True,
            'message': f'Monitoring started for {len(product_ids)} selected products...',
            'background': True
        }
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse(results)
        else:
            messages.info(request, f'Monitoring started for {len(product_ids)} selected products. Progress will be shown on the dashboard.')
            return redirect('dashboard:home')
    
    return HttpResponseBadRequest('Invalid request method')


@login_required
@user_passes_test(is_staff)
def test_scraper(request):
    """Test scraper functionality and return detailed results."""
    from .scrapers_browser import scrape_jumia_browser
    import traceback
    
    # Test with a known Jumia product
    test_product = "iPhone 15"
    results = {
        'test_product': test_product,
        'scraper_result': None,
        'error': None,
        'traceback': None
    }
    
    try:
        scraper_result = scrape_jumia_browser(test_product, threshold=90)
        results['scraper_result'] = scraper_result
        
        # Check if browser is working
        if scraper_result.get('error'):
            results['error'] = scraper_result['error']
        
    except Exception as e:
        results['error'] = str(e)
        results['traceback'] = traceback.format_exc()
    
    return JsonResponse(results)


@login_required
@user_passes_test(is_staff)
def get_monitoring_progress(request):
    """Get current monitoring progress via AJAX."""
    from .models import MonitorSettings
    
    try:
        # Get fresh settings from database (bypass cache)
        settings = MonitorSettings.objects.get(pk=1)
    except MonitorSettings.DoesNotExist:
        # Create default settings if they don't exist
        settings = MonitorSettings.objects.create(pk=1)
    
    # Calculate progress percentage if total_products > 0
    progress_percentage = 0.0
    if settings.total_products > 0:
        progress_percentage = (settings.current_progress / settings.total_products) * 100
    
    return JsonResponse({
        'is_running': settings.is_running,
        'current_progress': settings.current_progress,
        'total_products': settings.total_products,
        'progress_percentage': round(progress_percentage, 1),
        'last_run_status': settings.last_run_status,
        'last_run_message': settings.last_run_message,
    })


@login_required
@user_passes_test(is_staff)
def monitoring_results(request):
    """View monitoring results with organized tabs."""
    from .models import SupplierProduct, MonitorSettings
    from shop.models import Product
    from django.db.models import Q, F, ExpressionWrapper, DecimalField, BooleanField, Case, When
    from decimal import Decimal
    
    # Get last run time
    settings = MonitorSettings.get_settings()
    last_run_at = settings.last_run_at
    
    # Get all monitored products that have been checked
    queryset = SupplierProduct.objects.select_related('product').filter(
        last_checked_at__isnull=False
    )
    
    # Found products
    found_products = queryset.filter(
        matched_supplier_name__isnull=False,
        fuzzy_match_score__gte=90
    ).annotate(
        price_difference=ExpressionWrapper(
            F('current_price') - F('product__price'),
            output_field=DecimalField()
        ),
        price_difference_percent=ExpressionWrapper(
            (F('current_price') - F('product__price')) / F('product__price') * 100,
            output_field=DecimalField()
        ),
        is_critical=Case(
            When(current_price__gt=F('product__price'), then=True),
            default=False,
            output_field=BooleanField()
        ),
        is_out_of_stock=Case(
            When(current_stock=False, then=True),
            default=False,
            output_field=BooleanField()
        )
    ).order_by('is_critical', '-price_difference')
    
    # Not found products
    not_found_products = queryset.filter(
        Q(matched_supplier_name__isnull=True) | Q(fuzzy_match_score__lt=90)
    ).order_by('-last_checked_at')
    
    # Critical items (where supplier price is higher than yours)
    critical_items = found_products.filter(current_price__gt=F('product__price')).order_by('-price_difference')
    
    # Out of stock items
    out_of_stock_items = found_products.filter(
        current_stock=False
    ).order_by('-last_checked_at')
    
    context = {
        'last_run_at': last_run_at,
        'found_products': found_products,
        'not_found_products': not_found_products,
        'critical_items': critical_items,
        'out_of_stock_items': out_of_stock_items,
        'stats': {
            'total_scanned': queryset.count(),
            'found_count': found_products.count(),
            'not_found_count': not_found_products.count(),
            'critical_count': critical_items.count(),
            'out_of_stock_count': out_of_stock_items.count(),
        }
    }
    
    return render(request, 'product_monitor/monitoring_results.html', context)
