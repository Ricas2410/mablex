from decimal import Decimal
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.db.models import Q, Avg, Count, F
from django.core.paginator import Paginator
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.utils import timezone

from .models import (
    Product, Category, Banner, Brand, Review, Promotion, Advert,
    HomepageSection, SEOContent, DeliveryZone
)
from accounts.models import NewsletterSubscriber


def home(request):
    """Homepage with banners, featured products, and categories."""
    from django.core.cache import cache
    from dashboard.models import SiteSettings, HeroImage
    
    # Always fetch hero images fresh (not cached) since they change frequently
    site_settings = SiteSettings.get_settings()
    hero_images = list(site_settings.hero_images.filter(is_active=True).order_by('order', 'created_at'))
    
    # Try to get cached data first
    cache_key = 'homepage_data'
    cached_data = cache.get(cache_key)
    
    if cached_data:
        # Add fresh hero_images to cached data
        cached_data['hero_images'] = hero_images
        return render(request, 'shop/home.html', cached_data)
    
    # Optimized queries with select_related for foreign keys
    banners = Banner.objects.filter(is_active=True, position='hero').order_by('order')[:5]
    
    # Base queryset with optimized relations
    base_products = Product.objects.filter(is_active=True).select_related('category', 'brand')
    
    featured_products = base_products.filter(is_featured=True)[:10]
    trending_products = base_products.filter(is_trending=True)[:10]
    new_arrivals = base_products.order_by('-created_at')[:10]
    categories = Category.objects.filter(is_active=True, parent__isnull=True).order_by('order')[:8]
    
    # Products on sale (flash deals)
    on_sale_products = base_products.filter(
        compare_at_price__isnull=False
    ).exclude(compare_at_price__lte=models.F('price'))[:10]
    
    # Deals You Don't Want to Miss - Products with 40%+ discount
    all_on_sale = base_products.filter(
        compare_at_price__isnull=False
    ).exclude(compare_at_price__lte=models.F('price'))
    
    mega_deals = []
    for product in all_on_sale[:50]:  # Check first 50 sale products
        if product.discount_percentage >= 40:
            mega_deals.append(product)
        if len(mega_deals) >= 12:
            break
    
    # Featured brands (all active brands)
    brands = Brand.objects.filter(is_active=True).order_by('name')[:12]
    
    # Categories with products for Jumia-style display
    categories_with_products = []
    all_categories = Category.objects.filter(is_active=True, parent__isnull=True).order_by('order')[:10]
    for cat in all_categories:
        # Get products from this category and its children
        category_ids = [cat.id] + list(cat.children.values_list('id', flat=True))
        cat_products = base_products.filter(category_id__in=category_ids)[:12]
        if cat_products.exists():
            categories_with_products.append({
                'category': cat,
                'products': list(cat_products),
                'count': cat_products.count() if cat_products.count() < 12 else '12+'
            })
    
    # Secondary/promo banners
    promo_banners = Banner.objects.filter(is_active=True, position='promo').order_by('order')[:4]
    
    # Best sellers (most viewed)
    best_sellers = base_products.order_by('-views_count')[:10]
    
    # Active promotions (Flash Sales, Black Friday, Weekend Deals, etc.)
    now = timezone.now()
    active_promotions = Promotion.objects.filter(
        is_active=True,
        start_date__lte=now,
        end_date__gte=now
    ).order_by('-priority')
    
    # Get products from active promotions
    flash_sale = active_promotions.filter(promotion_type='flash_sale').first()
    flash_sale_products = flash_sale.get_products()[:8] if flash_sale else []
    
    weekend_sale = active_promotions.filter(
        promotion_type__in=['friday_deals', 'weekend_sale']
    ).first()
    weekend_sale_products = weekend_sale.get_products()[:8] if weekend_sale else []
    
    # Special promotions (Black Friday, Holiday, etc.)
    special_promotion = active_promotions.filter(
        promotion_type__in=['holiday', 'seasonal', 'clearance']
    ).first()
    
    # Adverts by position
    adverts = {
        'homepage_top': Advert.objects.filter(
            is_active=True, position='homepage_top'
        ).filter(
            Q(start_date__isnull=True) | Q(start_date__lte=now)
        ).filter(
            Q(end_date__isnull=True) | Q(end_date__gte=now)
        ).order_by('-priority').first(),
        'homepage_middle': Advert.objects.filter(
            is_active=True, position='homepage_middle'
        ).filter(
            Q(start_date__isnull=True) | Q(start_date__lte=now)
        ).filter(
            Q(end_date__isnull=True) | Q(end_date__gte=now)
        ).order_by('-priority').first(),
        'homepage_bottom': Advert.objects.filter(
            is_active=True, position='homepage_bottom'
        ).filter(
            Q(start_date__isnull=True) | Q(start_date__lte=now)
        ).filter(
            Q(end_date__isnull=True) | Q(end_date__gte=now)
        ).order_by('-priority').first(),
        'popup': Advert.objects.filter(
            is_active=True, position='popup'
        ).filter(
            Q(start_date__isnull=True) | Q(start_date__lte=now)
        ).filter(
            Q(end_date__isnull=True) | Q(end_date__gte=now)
        ).order_by('-priority').first(),
    }
    
    # Homepage sections (admin-managed like Jumia)
    homepage_sections = HomepageSection.objects.filter(is_active=True).prefetch_related(
        'products', 'categories', 'brands'
    )
    # Filter to only live sections
    live_sections = []
    for section in homepage_sections:
        if section.is_live:
            section.section_products = section.get_products()
            live_sections.append(section)
    
    # SEO content for homepage
    seo_content = SEOContent.objects.filter(page='home', is_active=True).first()
    
    # All products for "Load More" functionality
    all_products_count = Product.objects.filter(is_active=True).count()
    
    context = {
        'banners': banners,
        'featured_products': featured_products,
        'trending_products': trending_products,
        'new_arrivals': new_arrivals,
        'categories': categories,
        'on_sale_products': on_sale_products,
        'brands': brands,
        'promo_banners': promo_banners,
        'best_sellers': best_sellers,
        'mega_deals': mega_deals,  # Deals You Don't Want to Miss (40%+ off)
        # Promotions
        'active_promotions': active_promotions,
        'flash_sale': flash_sale,
        'flash_sale_products': flash_sale_products,
        'weekend_sale': weekend_sale,
        'weekend_sale_products': weekend_sale_products,
        'special_promotion': special_promotion,
        # Adverts
        'adverts': adverts,
        # Hero Images
        'hero_images': hero_images,
        # Homepage Sections (Jumia-style)
        'homepage_sections': live_sections,
        # Categories with products (Jumia-style)
        'categories_with_products': categories_with_products,
        # SEO Content
        'seo_content': seo_content,
        # Product counts for load more
        'all_products_count': all_products_count,
    }
    
    # Cache for 5 minutes
    cache.set(cache_key, context, 300)
    
    return render(request, 'shop/home.html', context)


def shop(request):
    """Main shop page with all products and filters."""
    # Optimized queries with select_related
    products = Product.objects.filter(is_active=True).select_related('category', 'brand')
    categories = Category.objects.filter(is_active=True, parent__isnull=True)
    brands = Brand.objects.filter(is_active=True)
    
    # Filters
    category_slug = request.GET.get('category')
    brand_slug = request.GET.get('brand')
    min_price = request.GET.get('min_price')
    max_price = request.GET.get('max_price')
    gender = request.GET.get('gender')
    size = request.GET.get('size')
    on_sale = request.GET.get('on_sale')
    sort_by = request.GET.get('sort', '-created_at')
    
    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
        # Include subcategories
        category_ids = [category.id] + list(category.children.values_list('id', flat=True))
        products = products.filter(category_id__in=category_ids)
    
    if brand_slug:
        products = products.filter(brand__slug=brand_slug)
    
    if min_price:
        products = products.filter(price__gte=min_price)
    
    if max_price:
        products = products.filter(price__lte=max_price)
    
    if gender and gender != 'all':
        products = products.filter(gender=gender)
    
    if size:
        # Filter products that have this size in stock
        from shop.models import ProductVariation
        product_ids = ProductVariation.objects.filter(
            size=size, is_active=True, stock__gt=0
        ).values_list('product_id', flat=True)
        products = products.filter(id__in=product_ids)
    
    if on_sale == 'true':
        products = products.filter(compare_at_price__isnull=False).exclude(compare_at_price__lte=models.F('price'))
    
    # Sorting
    if sort_by.startswith('discount_'):
        # Filter by minimum discount percentage
        min_discount = int(sort_by.split('_')[1])
        products = products.filter(
            compare_at_price__isnull=False
        ).annotate(
            discount_percentage=models.ExpressionWrapper(
                (models.F('compare_at_price') - models.F('price')) * 100.0 / models.F('compare_at_price'),
                output_field=models.FloatField()
            )
        ).filter(discount_percentage__gte=min_discount).order_by('-discount_percentage')
    else:
        sort_options = {
            '-created_at': '-created_at',
            'price_low': 'price',
            'price_high': '-price',
            'popular': '-views_count',
            'name': 'name',
        }
        products = products.order_by(sort_options.get(sort_by, '-created_at'))
    
    # Pagination - 80 items per page
    paginator = Paginator(products, 80)
    page = request.GET.get('page', 1)
    products = paginator.get_page(page)
    
    # Get available sizes for filtering
    from shop.models import ProductVariation
    available_sizes = ProductVariation.objects.filter(
        is_active=True, stock__gt=0
    ).values_list('size', flat=True).distinct()
    
    # Get shop top banner ads
    now = timezone.now()
    shop_banners = Banner.objects.filter(
        is_active=True,
        position='shop_top'
    ).filter(
        models.Q(start_date__isnull=True) | models.Q(start_date__lte=now)
    ).filter(
        models.Q(end_date__isnull=True) | models.Q(end_date__gte=now)
    ).order_by('order')[:4]  # Max 4 banners
    
    context = {
        'products': products,
        'categories': categories,
        'brands': brands,
        'available_sizes': available_sizes,
        'shop_banners': shop_banners,
        'current_filters': {
            'category': category_slug,
            'brand': brand_slug,
            'min_price': min_price,
            'max_price': max_price,
            'gender': gender,
            'size': size,
            'on_sale': on_sale,
            'sort': sort_by,
        }
    }
    return render(request, 'shop/shop.html', context)


def category_products(request, slug):
    """Products by category."""
    category = get_object_or_404(Category, slug=slug, is_active=True)
    
    # Include subcategories
    category_ids = [category.id] + list(category.children.values_list('id', flat=True))
    products = Product.objects.filter(is_active=True, category_id__in=category_ids)
    
    # Sorting
    sort_by = request.GET.get('sort', '-created_at')
    sort_options = {
        '-created_at': '-created_at',
        'price_low': 'price',
        'price_high': '-price',
        'popular': '-views_count',
    }
    products = products.order_by(sort_options.get(sort_by, '-created_at'))
    
    # Trending products in this category
    trending_products = Product.objects.filter(
        is_active=True, 
        category_id__in=category_ids,
        is_trending=True
    ).order_by('-views_count')[:8]
    
    # Best sellers in this category (using views as proxy for popularity)
    best_sellers = Product.objects.filter(
        is_active=True, 
        category_id__in=category_ids,
        is_featured=True
    ).order_by('-views_count')[:8]
    
    # New arrivals in this category
    new_arrivals = Product.objects.filter(
        is_active=True, 
        category_id__in=category_ids
    ).order_by('-created_at')[:8]
    
    # Pagination - 80 items per page
    paginator = Paginator(products, 80)
    page = request.GET.get('page', 1)
    products = paginator.get_page(page)
    
    context = {
        'category': category,
        'products': products,
        'subcategories': category.children.filter(is_active=True),
        'trending_products': trending_products,
        'best_sellers': best_sellers,
        'new_arrivals': new_arrivals,
        'current_sort': sort_by,
    }
    return render(request, 'shop/category.html', context)


def product_detail(request, slug):
    """Product detail page."""
    from .models import DeliveryZone
    
    product = get_object_or_404(Product, slug=slug, is_active=True)
    
    # Increment view count
    product.views_count += 1
    product.save(update_fields=['views_count'])
    
    # Get product images
    images = product.images.all()
    
    # Get delivery zones
    delivery_zones = DeliveryZone.objects.filter(is_active=True).order_by('order')
    
    # Get variations with full data
    variations = product.variations.filter(is_active=True)
    has_variations = variations.exists()
    
    # Organize variations by attribute type for easy template access
    variant_data = {
        'sizes': [],
        'colors': [],
        'storages': [],
        'rams': [],
        'volumes': [],
        'materials': [],
    }
    
    # Build unique attribute lists with stock info
    size_map = {}
    color_map = {}
    storage_map = {}
    ram_map = {}
    volume_map = {}
    material_map = {}
    
    for v in variations:
        if v.size and v.size not in size_map:
            size_map[v.size] = {'value': v.size, 'in_stock': v.stock > 0, 'stock': v.stock}
        elif v.size and size_map[v.size]['stock'] == 0 and v.stock > 0:
            size_map[v.size]['in_stock'] = True
            size_map[v.size]['stock'] = v.stock
            
        if v.color and v.color not in color_map:
            color_map[v.color] = {'value': v.color, 'code': v.color_code, 'in_stock': v.stock > 0, 'stock': v.stock}
        elif v.color and color_map[v.color]['stock'] == 0 and v.stock > 0:
            color_map[v.color]['in_stock'] = True
            color_map[v.color]['stock'] = v.stock
            
        if v.storage and v.storage not in storage_map:
            storage_map[v.storage] = {'value': v.storage, 'in_stock': v.stock > 0, 'stock': v.stock}
        elif v.storage and storage_map[v.storage]['stock'] == 0 and v.stock > 0:
            storage_map[v.storage]['in_stock'] = True
            storage_map[v.storage]['stock'] = v.stock
            
        if v.ram and v.ram not in ram_map:
            ram_map[v.ram] = {'value': v.ram, 'in_stock': v.stock > 0, 'stock': v.stock}
        elif v.ram and ram_map[v.ram]['stock'] == 0 and v.stock > 0:
            ram_map[v.ram]['in_stock'] = True
            ram_map[v.ram]['stock'] = v.stock
            
        if v.volume and v.volume not in volume_map:
            volume_map[v.volume] = {'value': v.volume, 'in_stock': v.stock > 0, 'stock': v.stock}
        elif v.volume and volume_map[v.volume]['stock'] == 0 and v.stock > 0:
            volume_map[v.volume]['in_stock'] = True
            volume_map[v.volume]['stock'] = v.stock
            
        if v.material and v.material not in material_map:
            material_map[v.material] = {'value': v.material, 'in_stock': v.stock > 0, 'stock': v.stock}
        elif v.material and material_map[v.material]['stock'] == 0 and v.stock > 0:
            material_map[v.material]['in_stock'] = True
            material_map[v.material]['stock'] = v.stock
    
    variant_data['sizes'] = list(size_map.values())
    variant_data['colors'] = list(color_map.values())
    variant_data['storages'] = list(storage_map.values())
    variant_data['rams'] = list(ram_map.values())
    variant_data['volumes'] = list(volume_map.values())
    variant_data['materials'] = list(material_map.values())
    
    # Check which attribute types are available for this product
    has_sizes = len(variant_data['sizes']) > 0
    has_colors = len(variant_data['colors']) > 0
    has_storages = len(variant_data['storages']) > 0
    has_rams = len(variant_data['rams']) > 0
    has_volumes = len(variant_data['volumes']) > 0
    has_materials = len(variant_data['materials']) > 0
    
    # Serialize variations to JSON for JavaScript
    import json
    variations_json = json.dumps([{
        'id': v.id,
        'size': v.size,
        'color': v.color,
        'color_code': v.color_code,
        'storage': v.storage,
        'ram': v.ram,
        'volume': v.volume,
        'material': v.material,
        'price': str(v.get_price()),
        'stock': v.stock,
        'in_stock': v.stock > 0,
        'sku': v.get_sku(),
        'display_name': v.get_display_name(),
    } for v in variations])
    
    # Get reviews
    reviews = product.reviews.filter(is_approved=True).select_related('user')
    
    # Similar products (same category, excluding current)
    similar_products = Product.objects.filter(
        is_active=True,
        category=product.category
    ).exclude(id=product.id).order_by('-views_count')[:8]
    
    # Customers also viewed (same brand or popular in category)
    also_viewed = Product.objects.filter(
        is_active=True
    ).exclude(id=product.id).order_by('-views_count')[:8]
    
    # You may also like (based on price range)
    price_min = product.price * Decimal('0.7')
    price_max = product.price * Decimal('1.3')
    you_may_like = Product.objects.filter(
        is_active=True,
        price__gte=price_min,
        price__lte=price_max
    ).exclude(id=product.id).exclude(
        id__in=similar_products.values_list('id', flat=True)
    ).order_by('?')[:8]
    
    # Check if user can review
    can_review = False
    user_review = None
    if request.user.is_authenticated:
        user_review = Review.objects.filter(product=product, user=request.user).first()
        if not user_review:
            # Check if user has purchased this product
            from orders.models import OrderItem
            can_review = OrderItem.objects.filter(
                order__user=request.user,
                order__payment_status='paid',
                product=product
            ).exists()
    
    # Get site settings for contact info
    from dashboard.models import SiteSettings
    site_settings = SiteSettings.get_settings()
    
    # Get delivery info for all zones (Jumia-style)
    from orders.delivery_helpers import get_all_zones_delivery_info
    delivery_regions_data = get_all_zones_delivery_info(product)
    
    # SEO Structured Data
    from .seo import get_product_structured_data, get_website_structured_data
    product_structured_data = get_product_structured_data(product, request)
    website_structured_data = get_website_structured_data(request)

    context = {
        'product': product,
        'images': images,
        'variations': variations,
        'variations_json': variations_json,
        'has_variations': has_variations,
        'variant_data': variant_data,
        'has_sizes': has_sizes,
        'has_colors': has_colors,
        'has_storages': has_storages,
        'has_rams': has_rams,
        'has_volumes': has_volumes,
        'has_materials': has_materials,
        'reviews': reviews,
        'similar_products': similar_products,
        'also_viewed': also_viewed,
        'you_may_like': you_may_like,
        'can_review': can_review,
        'user_review': user_review,
        'delivery_zones': delivery_zones,
        'delivery_regions_data': delivery_regions_data,
        'site_settings': site_settings,
        'product_structured_data': json.dumps(product_structured_data),
        'website_structured_data': json.dumps(website_structured_data),
    }
    return render(request, 'shop/product_detail.html', context)


def search(request):
    """Enhanced search with filters, sorting, and analytics."""
    from .models import SearchQuery
    
    query = request.GET.get('q', '').strip()
    products = Product.objects.filter(is_active=True)
    categories = Category.objects.filter(is_active=True, parent__isnull=True)
    brands = Brand.objects.filter(is_active=True)
    
    # Get filters
    category_slug = request.GET.get('category')
    brand_slug = request.GET.get('brand')
    min_price = request.GET.get('min_price')
    max_price = request.GET.get('max_price')
    in_stock = request.GET.get('in_stock')
    rating = request.GET.get('rating')
    sort_by = request.GET.get('sort', 'relevance')
    
    results_count = 0
    
    if query:
        # Advanced search with weighted relevance
        from django.db.models import Case, When, Value, IntegerField
        
        # Search in multiple fields
        search_filter = (
            Q(name__icontains=query) |
            Q(description__icontains=query) |
            Q(short_description__icontains=query) |
            Q(sku__icontains=query) |
            Q(brand__name__icontains=query) |
            Q(category__name__icontains=query) |
            Q(meta_title__icontains=query) |
            Q(meta_description__icontains=query)
        )
        
        # Add relevance scoring (name matches are most relevant)
        products = products.filter(search_filter).annotate(
            relevance=Case(
                When(name__iexact=query, then=Value(100)),
                When(name__istartswith=query, then=Value(80)),
                When(name__icontains=query, then=Value(60)),
                When(brand__name__icontains=query, then=Value(50)),
                When(category__name__icontains=query, then=Value(40)),
                When(short_description__icontains=query, then=Value(30)),
                When(sku__icontains=query, then=Value(20)),
                default=Value(10),
                output_field=IntegerField(),
            )
        ).distinct()
        
        results_count = products.count()
        
        # Log search query for analytics
        SearchQuery.objects.create(
            query=query.lower(),
            user=request.user if request.user.is_authenticated else None,
            results_count=results_count
        )
    
    # Apply filters
    if category_slug:
        category = Category.objects.filter(slug=category_slug).first()
        if category:
            category_ids = [category.id] + list(category.children.values_list('id', flat=True))
            products = products.filter(category_id__in=category_ids)
    
    if brand_slug:
        products = products.filter(brand__slug=brand_slug)
    
    if min_price:
        try:
            products = products.filter(price__gte=Decimal(min_price))
        except:
            pass
    
    if max_price:
        try:
            products = products.filter(price__lte=Decimal(max_price))
        except:
            pass
    
    if in_stock == 'true':
        products = products.filter(stock__gt=0)
    
    if rating:
        try:
            min_rating = int(rating)
            products = products.annotate(
                avg_rating=Avg('reviews__rating')
            ).filter(avg_rating__gte=min_rating)
        except:
            pass
    
    # Sorting
    sort_options = {
        'relevance': '-relevance' if query else '-created_at',
        'newest': '-created_at',
        'price_low': 'price',
        'price_high': '-price',
        'popular': '-views_count',
        'rating': '-avg_rating' if rating else '-views_count',
        'name': 'name',
    }
    
    order_field = sort_options.get(sort_by, '-created_at')
    if order_field == '-relevance' and not query:
        order_field = '-created_at'
    
    try:
        products = products.order_by(order_field)
    except:
        products = products.order_by('-created_at')
    
    # Get trending searches for suggestions
    trending_searches = SearchQuery.get_trending_searches(limit=8)
    
    # Pagination - 24 items per page
    paginator = Paginator(products, 24)
    page = request.GET.get('page', 1)
    products = paginator.get_page(page)
    
    # Price range for filter
    from django.db.models import Min, Max
    price_range = Product.objects.filter(is_active=True).aggregate(
        min_price=Min('price'),
        max_price=Max('price')
    )
    
    context = {
        'query': query,
        'products': products,
        'results_count': results_count,
        'categories': categories,
        'brands': brands,
        'trending_searches': trending_searches,
        'price_range': price_range,
        'current_filters': {
            'category': category_slug,
            'brand': brand_slug,
            'min_price': min_price,
            'max_price': max_price,
            'in_stock': in_stock,
            'rating': rating,
            'sort': sort_by,
        }
    }
    return render(request, 'shop/search.html', context)


def search_autocomplete(request):
    """API endpoint for search autocomplete suggestions."""
    from .models import SearchQuery
    
    query = request.GET.get('q', '').strip()
    
    if len(query) < 2:
        return JsonResponse({'suggestions': []})
    
    suggestions = []
    
    # Get product name matches
    products = Product.objects.filter(
        is_active=True,
        name__icontains=query
    ).values('name', 'slug').distinct()[:5]
    
    for p in products:
        suggestions.append({
            'type': 'product',
            'text': p['name'],
            'url': f"/product/{p['slug']}/"
        })
    
    # Get category matches
    categories = Category.objects.filter(
        is_active=True,
        name__icontains=query
    ).values('name', 'slug')[:3]
    
    for c in categories:
        suggestions.append({
            'type': 'category',
            'text': c['name'],
            'url': f"/shop/category/{c['slug']}/"
        })
    
    # Get brand matches
    brands = Brand.objects.filter(
        is_active=True,
        name__icontains=query
    ).values('name', 'slug')[:3]
    
    for b in brands:
        suggestions.append({
            'type': 'brand',
            'text': b['name'],
            'url': f"/shop/?brand={b['slug']}"
        })
    
    # Get previous search suggestions
    search_suggestions = SearchQuery.get_suggestions(query, limit=3)
    for s in search_suggestions:
        if not any(sug['text'].lower() == s['query'].lower() for sug in suggestions):
            suggestions.append({
                'type': 'search',
                'text': s['query'],
                'url': f"/search/?q={s['query']}"
            })
    
    return JsonResponse({'suggestions': suggestions[:10]})


def recently_viewed_products(request):
    """API endpoint to fetch recently viewed products by IDs."""
    ids = request.GET.get('ids', '')
    
    if not ids:
        return JsonResponse({'products': []})
    
    try:
        product_ids = [int(id.strip()) for id in ids.split(',') if id.strip().isdigit()]
    except ValueError:
        return JsonResponse({'products': []})
    
    if not product_ids:
        return JsonResponse({'products': []})
    
    # Fetch products preserving order
    products = Product.objects.filter(id__in=product_ids, is_active=True)
    products_dict = {p.id: p for p in products}
    
    result = []
    for pid in product_ids:
        if pid in products_dict:
            p = products_dict[pid]
            result.append({
                'id': p.id,
                'name': p.name,
                'slug': p.slug,
                'price': str(p.compare_at_price) if p.is_on_sale else str(p.price),
                'sale_price': str(p.price) if p.is_on_sale else None,
                'image': p.image.url if p.image else '',
                'url': f'/product/{p.slug}/',
            })
    
    return JsonResponse({'products': result})


@require_POST
def newsletter_subscribe(request):
    """Newsletter subscription."""
    from django.core.mail import send_mail
    from django.template.loader import render_to_string
    from django.conf import settings
    
    email = request.POST.get('email', '').strip().lower()
    
    if not email:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'message': 'Email is required'})
        messages.error(request, 'Email is required')
        return redirect(request.META.get('HTTP_REFERER', '/'))
    
    subscriber, created = NewsletterSubscriber.objects.get_or_create(email=email)
    
    if created:
        message = 'Thank you for subscribing to our newsletter!'
        # Send welcome email
        try:
            subject = 'Welcome to Mablex Store Newsletter!'
            html_message = render_to_string('emails/newsletter_welcome.html', {
                'email': email,
                'site_name': 'Mablex Store',
            })
            send_mail(
                subject=subject,
                message=f'Thank you for subscribing to Mablex Store newsletter! You will now receive exclusive deals, new arrivals, and special offers.',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[email],
                html_message=html_message,
                fail_silently=True,
            )
        except Exception:
            pass  # Don't fail subscription if email fails
    else:
        if subscriber.is_active:
            message = 'You are already subscribed to our newsletter.'
        else:
            subscriber.is_active = True
            subscriber.save()
            message = 'Welcome back! Your subscription has been reactivated.'
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'message': message})
    
    messages.success(request, message)
    return redirect(request.META.get('HTTP_REFERER', '/'))


# Static pages
def about(request):
    return render(request, 'shop/about.html')


def contact(request):
    if request.method == 'POST':
        # Handle contact form submission
        messages.success(request, 'Thank you for your message. We will get back to you soon!')
        return redirect('shop:contact')
    return render(request, 'shop/contact.html')


def terms(request):
    return render(request, 'shop/terms.html')


def privacy(request):
    return render(request, 'shop/privacy.html')


def faqs(request):
    return render(request, 'shop/faqs.html')


def shipping(request):
    return render(request, 'shop/shipping.html')


def returns(request):
    return render(request, 'shop/returns.html')


def pwa_manifest(request):
    """Generate PWA manifest.json dynamically from site settings."""
    from dashboard.models import SiteSettings
    settings = SiteSettings.get_settings()
    
    # Use logo as fallback if PWA icons not uploaded
    if settings.pwa_icon_192:
        icon_192 = settings.pwa_icon_192.url
    elif settings.logo:
        icon_192 = settings.logo.url
    else:
        # Construct full URL to avoid 404
        icon_192 = request.build_absolute_uri('/static/images/icon-192.png')
    
    if settings.pwa_icon_512:
        icon_512 = settings.pwa_icon_512.url
    elif settings.logo:
        icon_512 = settings.logo.url
    else:
        icon_512 = request.build_absolute_uri('/static/images/icon-512.png')
    
    manifest = {
        "name": settings.pwa_name or "Mablex Store",
        "short_name": settings.pwa_short_name or "Mablex",
        "description": settings.site_description or "Premium perfumes, beauty, and fashion in Ghana",
        "start_url": "/",
        "display": "standalone",
        "background_color": settings.pwa_background_color or "#FFFFFF",
        "theme_color": settings.pwa_theme_color or "#F59E0B",
        "orientation": "portrait-primary",
        "scope": "/",
        "icons": [
            {
                "src": icon_192,
                "sizes": "192x192",
                "type": "image/png",
                "purpose": "any maskable"
            },
            {
                "src": icon_512,
                "sizes": "512x512",
                "type": "image/png",
                "purpose": "any maskable"
            }
        ],
        "categories": ["shopping", "lifestyle"],
        "screenshots": [],
        "shortcuts": [
            {
                "name": "Shop All Products",
                "short_name": "Shop",
                "description": "Browse all products",
                "url": "/shop/",
                "icons": [{"src": icon_192, "sizes": "192x192"}]
            },
            {
                "name": "My Cart",
                "short_name": "Cart",
                "description": "View shopping cart",
                "url": "/cart/",
                "icons": [{"src": icon_192, "sizes": "192x192"}]
            }
        ]
    }
    
    return JsonResponse(manifest)


def pwa_service_worker(request):
    """Serve the service worker JavaScript."""
    from django.http import HttpResponse
    
    sw_content = '''
// Mablex Store Service Worker
const CACHE_NAME = 'mablex-store-v1';
const OFFLINE_URL = '/offline/';

// Assets to cache on install
const ASSETS_TO_CACHE = [
    '/',
    '/offline/',
    '/static/images/logo.png',
    'https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap'
];

// Install event
self.addEventListener('install', (event) => {
    event.waitUntil(
        caches.open(CACHE_NAME).then((cache) => {
            return cache.addAll(ASSETS_TO_CACHE);
        })
    );
    self.skipWaiting();
});

// Activate event
self.addEventListener('activate', (event) => {
    event.waitUntil(
        caches.keys().then((cacheNames) => {
            return Promise.all(
                cacheNames
                    .filter((name) => name !== CACHE_NAME)
                    .map((name) => caches.delete(name))
            );
        })
    );
    self.clients.claim();
});

// Fetch event - Network first, fallback to cache
self.addEventListener('fetch', (event) => {
    // Skip non-GET requests
    if (event.request.method !== 'GET') return;
    
    // Skip admin and API requests
    if (event.request.url.includes('/dashboard/') || 
        event.request.url.includes('/api/') ||
        event.request.url.includes('/admin/')) {
        return;
    }

    event.respondWith(
        fetch(event.request)
            .then((response) => {
                // Clone the response before caching
                const responseClone = response.clone();
                
                // Cache successful responses
                if (response.status === 200) {
                    caches.open(CACHE_NAME).then((cache) => {
                        cache.put(event.request, responseClone);
                    });
                }
                
                return response;
            })
            .catch(() => {
                // Try to serve from cache
                return caches.match(event.request).then((cachedResponse) => {
                    if (cachedResponse) {
                        return cachedResponse;
                    }
                    
                    // Return offline page for navigation requests
                    if (event.request.mode === 'navigate') {
                        return caches.match(OFFLINE_URL);
                    }
                    
                    return new Response('Offline', { status: 503 });
                });
            })
    );
});

// Push notification event
self.addEventListener('push', (event) => {
    const options = {
        body: event.data ? event.data.text() : 'New notification from Mablex Store',
        icon: '/static/images/icon-192.png',
        badge: '/static/images/badge-72.png',
        vibrate: [100, 50, 100],
        data: {
            dateOfArrival: Date.now(),
            primaryKey: 1
        },
        actions: [
            { action: 'explore', title: 'View' },
            { action: 'close', title: 'Close' }
        ]
    };

    event.waitUntil(
        self.registration.showNotification('Mablex Store', options)
    );
});

// Notification click event
self.addEventListener('notificationclick', (event) => {
    event.notification.close();
    
    if (event.action === 'explore') {
        event.waitUntil(clients.openWindow('/'));
    }
});
'''
    
    return HttpResponse(sw_content, content_type='application/javascript')


def offline_page(request):
    """Offline fallback page for PWA."""
    return render(request, 'shop/offline.html')


def product_api(request, slug):
    """API endpoint for product quick view."""
    product = get_object_or_404(Product, slug=slug, is_active=True)
    
    # Get average rating
    avg_rating = product.reviews.filter(is_approved=True).aggregate(Avg('rating'))['rating__avg'] or 0
    review_count = product.reviews.filter(is_approved=True).count()
    
    # Get variations
    variations = []
    for v in product.variations.all():
        variations.append({
            'id': v.id,
            'name': f"{v.size or ''} {v.color or ''}".strip() or v.sku,
            'sku': v.sku,
            'price_adjustment': float(v.price_adjustment) if v.price_adjustment else 0,
            'stock': v.stock,
        })
    
    data = {
        'id': product.id,
        'name': product.name,
        'slug': product.slug,
        'short_description': product.short_description or '',
        'price': float(product.price),
        'compare_at_price': float(product.compare_at_price) if product.compare_at_price else None,
        'image': product.image.url if product.image else None,
        'stock': product.stock,
        'rating': round(avg_rating, 1),
        'review_count': review_count,
        'category': {
            'name': product.category.name if product.category else None,
            'slug': product.category.slug if product.category else None,
        },
        'brand': {
            'name': product.brand.name if product.brand else None,
        },
        'variations': variations,
    }
    
    return JsonResponse(data)


def product_variations_api(request, product_id):
    """API endpoint for product variations with stock info (Jumia-style modal)."""
    product = get_object_or_404(Product, id=product_id, is_active=True)
    
    variations = []
    for v in product.variations.filter(is_active=True):
        price = float(product.price) + (float(v.price_adjustment) if v.price_adjustment else 0)
        compare_price = None
        if product.compare_at_price:
            compare_price = float(product.compare_at_price) + (float(v.price_adjustment) if v.price_adjustment else 0)
        
        variations.append({
            'id': v.id,
            'size': v.size,
            'color': v.color,
            'sku': v.sku,
            'price': round(price, 2),
            'compare_price': round(compare_price, 2) if compare_price else None,
            'stock': v.stock,
        })
    
    # If no variations, create a default one based on the product
    if not variations:
        variations.append({
            'id': 0,
            'size': None,
            'color': None,
            'sku': product.sku,
            'price': round(float(product.price), 2),
            'compare_price': round(float(product.compare_at_price), 2) if product.compare_at_price else None,
            'stock': product.stock,
        })
    
    return JsonResponse({'variations': variations})


@require_POST
def notify_stock(request, product_id):
    """Sign up for stock notification."""
    from .models import StockNotification
    
    product = get_object_or_404(Product, id=product_id)
    email = request.POST.get('email', '').strip()
    variation_id = request.POST.get('variation_id')
    
    if not email:
        if request.user.is_authenticated:
            email = request.user.email
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': False, 'message': 'Email is required'})
            messages.error(request, 'Email is required')
            return redirect('shop:product_detail', slug=product.slug)
    
    variation = None
    if variation_id:
        from .models import ProductVariation
        variation = ProductVariation.objects.filter(id=variation_id, product=product).first()
    
    # Create or get notification
    notification, created = StockNotification.objects.get_or_create(
        product=product,
        email=email,
        variation=variation,
        defaults={
            'user': request.user if request.user.is_authenticated else None,
        }
    )
    
    if created:
        message = "We'll notify you when this product is back in stock!"
    else:
        message = "You're already signed up for stock notifications."
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'message': message})
    
    messages.success(request, message)
    return redirect('shop:product_detail', slug=product.slug)


def compare_products(request):
    """Product comparison page."""
    from .models import ProductComparison
    
    # Get or create comparison list
    session_key = request.session.session_key
    if not session_key:
        request.session.create()
        session_key = request.session.session_key
    
    if request.user.is_authenticated:
        comparison, _ = ProductComparison.objects.get_or_create(
            user=request.user,
            defaults={'session_key': session_key}
        )
    else:
        comparison, _ = ProductComparison.objects.get_or_create(
            session_key=session_key,
            user__isnull=True
        )
    
    products = comparison.products.all().select_related('category', 'brand')
    
    context = {
        'products': products,
        'max_products': 4,
    }
    return render(request, 'shop/compare.html', context)


@require_POST
def add_to_compare(request, product_id):
    """Add product to comparison list."""
    from .models import ProductComparison
    
    product = get_object_or_404(Product, id=product_id, is_active=True)
    
    session_key = request.session.session_key
    if not session_key:
        request.session.create()
        session_key = request.session.session_key
    
    if request.user.is_authenticated:
        comparison, _ = ProductComparison.objects.get_or_create(
            user=request.user,
            defaults={'session_key': session_key}
        )
    else:
        comparison, _ = ProductComparison.objects.get_or_create(
            session_key=session_key,
            user__isnull=True
        )
    
    # Limit to 4 products
    if comparison.products.count() >= 4:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': False, 
                'message': 'You can compare up to 4 products at a time'
            })
        messages.warning(request, 'You can compare up to 4 products at a time')
        return redirect(request.META.get('HTTP_REFERER', 'shop:shop'))
    
    comparison.products.add(product)
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'success': True,
            'message': f'{product.name} added to comparison',
            'compare_count': comparison.products.count()
        })
    
    messages.success(request, f'{product.name} added to comparison')
    return redirect(request.META.get('HTTP_REFERER', 'shop:shop'))


@require_POST
def remove_from_compare(request, product_id):
    """Remove product from comparison list."""
    from .models import ProductComparison
    
    product = get_object_or_404(Product, id=product_id)
    
    session_key = request.session.session_key
    if request.user.is_authenticated:
        comparison = ProductComparison.objects.filter(user=request.user).first()
    else:
        comparison = ProductComparison.objects.filter(
            session_key=session_key, 
            user__isnull=True
        ).first()
    
    if comparison:
        comparison.products.remove(product)
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'success': True,
            'message': f'{product.name} removed from comparison',
            'compare_count': comparison.products.count() if comparison else 0
        })
    
    messages.success(request, f'{product.name} removed from comparison')
    return redirect('shop:compare')


def promotions(request):
    """Sales & Promotions page showing products with 50%+ discount."""
    # Products where compare_at_price is at least double the current price
    discounted_products = Product.objects.filter(
        is_active=True,
        compare_at_price__isnull=False,
        compare_at_price__gte=F('price') * 2
    ).select_related('category', 'brand').order_by('-updated_at')
    
    # Also include items explicitly marked as deals and currently on sale
    deal_products = Product.objects.filter(
        is_active=True,
        is_deal=True,
        compare_at_price__isnull=False,
        compare_at_price__gt=F('price')
    ).select_related('category', 'brand')
    
    promotions_products = (discounted_products | deal_products).distinct()
    
    paginator = Paginator(promotions_products, 24)
    page = request.GET.get('page', 1)
    products = paginator.get_page(page)
    
    context = {
        'products': products,
        'total_promotions': paginator.count,
        'min_discount': 50,
    }
    return render(request, 'shop/promotions.html', context)


def promotion_detail(request, slug):
    """Single promotion page with products."""
    now = timezone.now()
    
    promotion = get_object_or_404(
        Promotion,
        slug=slug,
        is_active=True,
        start_date__lte=now,
        end_date__gte=now
    )
    
    products = promotion.get_products()
    
    # Pagination
    paginator = Paginator(products, 12)
    page = request.GET.get('page', 1)
    products = paginator.get_page(page)
    
    # Related promotions
    related = Promotion.objects.filter(
        is_active=True,
        start_date__lte=now,
        end_date__gte=now
    ).exclude(id=promotion.id)[:3]
    
    context = {
        'promotion': promotion,
        'products': products,
        'related_promotions': related,
    }
    return render(request, 'shop/promotion_detail.html', context)


def flash_sale(request):
    """Flash sale page - shows products marked as deals."""
    now = timezone.now()
    
    # Get products marked as deals (is_deal=True)
    deal_products = Product.objects.filter(
        is_active=True,
        is_deal=True
    ).select_related('category', 'brand').order_by('-created_at')
    
    # Also get active flash sales for banner display
    flash_sales = Promotion.objects.filter(
        is_active=True,
        promotion_type='flash_sale',
        start_date__lte=now,
        end_date__gte=now
    ).order_by('-priority')
    
    # If there are active flash sales, include those products too
    if flash_sales.exists():
        for sale in flash_sales:
            sale_products = sale.get_products()
            deal_products = deal_products | sale_products
    
    # Remove duplicates
    deal_products = deal_products.distinct()
    
    # Pagination
    paginator = Paginator(deal_products, 48)
    page = request.GET.get('page', 1)
    products = paginator.get_page(page)
    
    # Get primary flash sale for banner
    primary_sale = flash_sales.first()
    
    context = {
        'flash_sales': flash_sales,
        'products': products,
        'primary_sale': primary_sale,
    }
    return render(request, 'shop/flash_sale.html', context)


def deals(request):
    """Friday & Weekend Deals page with products having 45%+ discount."""
    now = timezone.now()
    deal_type = request.GET.get('type', 'all')
    min_discount = request.GET.get('min_discount', 0)
    
    # Get all products on sale (compare_at_price higher than price)
    on_sale = Product.objects.filter(
        is_active=True,
        compare_at_price__isnull=False
    ).exclude(
        compare_at_price__lte=F('price')
    ).select_related('category', 'brand')
    
    # Calculate discount percentage and filter
    products_with_discount = []
    for product in on_sale:
        discount_pct = product.discount_percentage
        if discount_pct >= int(min_discount):
            products_with_discount.append({
                'product': product,
                'discount': discount_pct
            })
    
    # Sort by discount percentage (highest first)
    products_with_discount.sort(key=lambda x: x['discount'], reverse=True)
    
    # Separate high-discount products (45%+) for Friday deals
    friday_deals = [p for p in products_with_discount if p['discount'] >= 45]
    mega_deals = [p for p in products_with_discount if p['discount'] >= 60]
    
    # Get active promotions (Friday deals, weekend sales)
    friday_promotion = Promotion.objects.filter(
        is_active=True,
        promotion_type__in=['friday_deals', 'weekend_sale'],
        start_date__lte=now,
        end_date__gte=now
    ).first()
    
    # Active promotions for sidebar
    active_promotions = Promotion.objects.filter(
        is_active=True,
        start_date__lte=now,
        end_date__gte=now
    ).order_by('-priority')[:5]
    
    # Filter products based on type
    if deal_type == 'friday':
        filtered_products = friday_deals
    elif deal_type == 'mega':
        filtered_products = mega_deals
    else:
        filtered_products = products_with_discount
    
    # Pagination
    from django.core.paginator import Paginator as DjangoPaginator
    paginator = DjangoPaginator([p['product'] for p in filtered_products], 24)
    page = request.GET.get('page', 1)
    products = paginator.get_page(page)
    
    context = {
        'products': products,
        'friday_deals_count': len(friday_deals),
        'mega_deals_count': len(mega_deals),
        'total_deals_count': len(products_with_discount),
        'active_promotions': active_promotions,
        'friday_promotion': friday_promotion,
        'deal_type': deal_type,
        'min_discount': min_discount,
    }
    return render(request, 'shop/deals.html', context)


@require_POST
def submit_review(request, product_id):
    """Submit a product review."""
    from django.contrib.auth.decorators import login_required
    
    if not request.user.is_authenticated:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'message': 'Please login to submit a review'})
        messages.error(request, 'Please login to submit a review')
        return redirect('account_login')
    
    product = get_object_or_404(Product, id=product_id, is_active=True)
    
    # Check if user already reviewed
    existing_review = Review.objects.filter(product=product, user=request.user).first()
    if existing_review:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'message': 'You have already reviewed this product'})
        messages.warning(request, 'You have already reviewed this product')
        return redirect('shop:product_detail', slug=product.slug)
    
    # Get form data
    rating = request.POST.get('rating')
    title = request.POST.get('title', '').strip()
    comment = request.POST.get('comment', '').strip()
    
    # Validate rating
    try:
        rating = int(rating)
        if rating < 1 or rating > 5:
            raise ValueError()
    except (TypeError, ValueError):
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'message': 'Please select a rating between 1 and 5'})
        messages.error(request, 'Please select a rating between 1 and 5')
        return redirect('shop:product_detail', slug=product.slug)
    
    # Validate comment
    if not comment:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'message': 'Please write a review comment'})
        messages.error(request, 'Please write a review comment')
        return redirect('shop:product_detail', slug=product.slug)
    
    # Check if verified purchase
    from orders.models import OrderItem
    is_verified = OrderItem.objects.filter(
        order__user=request.user,
        order__payment_status='paid',
        product=product
    ).exists()
    
    # Create review
    review = Review.objects.create(
        product=product,
        user=request.user,
        rating=rating,
        title=title,
        comment=comment,
        is_verified_purchase=is_verified,
        is_approved=True  # Auto-approve for now, can be changed to False for moderation
    )
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'success': True, 
            'message': 'Thank you for your review!',
            'review': {
                'rating': review.rating,
                'title': review.title,
                'comment': review.comment,
                'user': request.user.get_full_name() or request.user.email,
                'date': review.created_at.strftime('%b %d, %Y'),
                'is_verified': review.is_verified_purchase
            }
        })
    
    messages.success(request, 'Thank you for your review!')
    return redirect('shop:product_detail', slug=product.slug)


@require_POST
def edit_review(request, review_id):
    """Edit a user's own review."""
    if not request.user.is_authenticated:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'message': 'Please login to edit your review'})
        messages.error(request, 'Please login to edit your review')
        return redirect('account_login')
    
    review = get_object_or_404(Review, id=review_id, user=request.user)
    
    # Get form data
    rating = request.POST.get('rating')
    title = request.POST.get('title', '').strip()
    comment = request.POST.get('comment', '').strip()
    
    # Validate rating
    try:
        rating = int(rating)
        if rating < 1 or rating > 5:
            raise ValueError()
    except (TypeError, ValueError):
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'message': 'Please select a rating between 1 and 5'})
        messages.error(request, 'Please select a rating between 1 and 5')
        return redirect('shop:product_detail', slug=review.product.slug)
    
    # Validate comment
    if not comment:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'message': 'Please write a review comment'})
        messages.error(request, 'Please write a review comment')
        return redirect('shop:product_detail', slug=review.product.slug)
    
    # Update review
    review.rating = rating
    review.title = title
    review.comment = comment
    review.save()
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'success': True, 
            'message': 'Your review has been updated!',
            'review': {
                'id': review.id,
                'rating': review.rating,
                'title': review.title,
                'comment': review.comment,
                'user': request.user.get_full_name() or request.user.email,
                'date': review.created_at.strftime('%b %d, %Y'),
                'is_verified': review.is_verified_purchase
            }
        })
    
    messages.success(request, 'Your review has been updated!')
    return redirect('shop:product_detail', slug=review.product.slug)


@require_POST
def delete_review(request, review_id):
    """Delete a user's own review."""
    if not request.user.is_authenticated:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'message': 'Please login to delete your review'})
        messages.error(request, 'Please login to delete your review')
        return redirect('account_login')
    
    review = get_object_or_404(Review, id=review_id, user=request.user)
    product_slug = review.product.slug
    review.delete()
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'message': 'Your review has been deleted'})
    
    messages.success(request, 'Your review has been deleted')
    return redirect('shop:product_detail', slug=product_slug)


# Import models at top level for F expressions
from django.db import models


def load_more_products(request):
    """API endpoint for infinite scroll / Load More functionality."""
    page = int(request.GET.get('page', 1))
    per_page = int(request.GET.get('per_page', 12))
    section = request.GET.get('section', 'all')
    category = request.GET.get('category')
    
    products = Product.objects.filter(is_active=True).select_related('category', 'brand')
    
    # Filter by section type
    if section == 'on_sale':
        products = products.filter(
            compare_at_price__isnull=False
        ).exclude(compare_at_price__lte=F('price'))
    elif section == 'trending':
        products = products.filter(is_trending=True).order_by('-views_count')
    elif section == 'featured':
        products = products.filter(is_featured=True)
    elif section == 'new':
        products = products.order_by('-created_at')
    elif section == 'popular':
        products = products.order_by('-views_count')
    else:
        products = products.order_by('-created_at')
    
    # Filter by category
    if category:
        products = products.filter(category__slug=category)
    
    # Pagination
    paginator = Paginator(products, per_page)
    page_obj = paginator.get_page(page)
    
    products_data = []
    for product in page_obj:
        products_data.append({
            'id': product.id,
            'name': product.name,
            'slug': product.slug,
            'url': product.get_absolute_url(),
            'image': product.image.url if product.image else '',
            'price': str(product.price),
            'compare_at_price': str(product.compare_at_price) if product.compare_at_price else None,
            'is_on_sale': product.is_on_sale,
            'discount_percentage': product.discount_percentage,
            'is_trending': product.is_trending,
            'is_in_stock': product.is_in_stock,
            'stock': product.stock,
            'category': {
                'name': product.category.name,
                'slug': product.category.slug,
            } if product.category else None,
            'rating': product.average_rating,
            'reviews_count': product.reviews_count,
        })
    
    return JsonResponse({
        'products': products_data,
        'has_next': page_obj.has_next(),
        'has_previous': page_obj.has_previous(),
        'current_page': page_obj.number,
        'total_pages': paginator.num_pages,
        'total_products': paginator.count,
    })


def get_delivery_info(request):
    """API endpoint to get delivery info for a location."""
    region = request.GET.get('region', '')
    
    # Get delivery zones
    zones = DeliveryZone.objects.filter(is_active=True)
    
    matching_zone = None
    for zone in zones:
        regions_list = [r.strip().lower() for r in zone.regions.split(',')]
        if region.lower() in regions_list:
            matching_zone = zone
            break
    
    if matching_zone:
        return JsonResponse({
            'found': True,
            'zone': {
                'name': matching_zone.name,
                'standard_estimate': matching_zone.get_delivery_estimate(),
                'standard_cost': str(matching_zone.standard_cost),
                'express_available': matching_zone.express_available,
                'express_min_days': matching_zone.express_min_days,
                'express_max_days': matching_zone.express_max_days,
                'express_cost': str(matching_zone.express_cost),
                'has_pickup': matching_zone.has_pickup_stations,
                'pickup_count': matching_zone.pickup_station_count,
            }
        })
    
    # Return default zone info
    from dashboard.models import SiteSettings
    settings = SiteSettings.get_settings()
    
    return JsonResponse({
        'found': False,
        'zone': {
            'name': 'Standard Delivery',
            'standard_estimate': '3-7 days',
            'standard_cost': str(settings.default_shipping_cost),
            'express_available': True,
            'express_min_days': 1,
            'express_max_days': 2,
            'express_cost': str(settings.express_shipping_cost),
            'has_pickup': False,
            'pickup_count': 0,
        }
    })


def homepage_section_products(request, section_slug):
    """API endpoint to get products for a specific homepage section."""
    page = int(request.GET.get('page', 1))
    per_page = int(request.GET.get('per_page', 12))
    
    section = get_object_or_404(HomepageSection, slug=section_slug, is_active=True)
    
    if not section.is_live:
        return JsonResponse({'error': 'Section not available'}, status=404)
    
    products = section.get_products()
    
    # For load more, we need to get beyond the initial limit
    if section.auto_populate and section.auto_criteria:
        # Re-fetch without limit for pagination
        products_qs = Product.objects.filter(is_active=True).select_related('category', 'brand')
        
        if section.auto_criteria == 'on_sale':
            products_qs = products_qs.filter(
                compare_at_price__isnull=False
            ).exclude(compare_at_price__lte=F('price'))
        elif section.auto_criteria == 'trending':
            products_qs = products_qs.filter(is_trending=True).order_by('-views_count')
        elif section.auto_criteria == 'featured':
            products_qs = products_qs.filter(is_featured=True)
        elif section.auto_criteria == 'new':
            products_qs = products_qs.order_by('-created_at')
        elif section.auto_criteria == 'popular':
            products_qs = products_qs.order_by('-views_count')
    else:
        # Get from manual selection + categories + brands
        product_ids = set(section.products.filter(is_active=True).values_list('id', flat=True))
        if section.categories.exists():
            category_products = Product.objects.filter(
                is_active=True, category__in=section.categories.all()
            ).values_list('id', flat=True)
            product_ids.update(category_products)
        if section.brands.exists():
            brand_products = Product.objects.filter(
                is_active=True, brand__in=section.brands.all()
            ).values_list('id', flat=True)
            product_ids.update(brand_products)
        products_qs = Product.objects.filter(id__in=product_ids, is_active=True).select_related('category', 'brand')
    
    # Pagination
    paginator = Paginator(products_qs, per_page)
    page_obj = paginator.get_page(page)
    
    products_data = []
    for product in page_obj:
        products_data.append({
            'id': product.id,
            'name': product.name,
            'slug': product.slug,
            'url': product.get_absolute_url(),
            'image': product.image.url if product.image else '',
            'price': str(product.price),
            'compare_at_price': str(product.compare_at_price) if product.compare_at_price else None,
            'is_on_sale': product.is_on_sale,
            'discount_percentage': product.discount_percentage,
            'is_trending': product.is_trending,
            'is_in_stock': product.is_in_stock,
            'stock': product.stock,
            'category': {
                'name': product.category.name,
                'slug': product.category.slug,
            } if product.category else None,
            'rating': product.average_rating,
            'reviews_count': product.reviews_count,
        })
    
    return JsonResponse({
        'section': {
            'name': section.name,
            'slug': section.slug,
        },
        'products': products_data,
        'has_next': page_obj.has_next(),
        'current_page': page_obj.number,
        'total_pages': paginator.num_pages,
    })

def dynamic_sitemap(request):
    """Serve a dynamic sitemap.xml."""
    from .seo import get_sitemap_urls
    from django.template.loader import render_to_string
    from django.http import HttpResponse
    from django.conf import settings
    
    urls = get_sitemap_urls()
    
    # Use CANONICAL_DOMAIN from settings to ensure HTTPS
    base_url = getattr(settings, 'CANONICAL_DOMAIN', 'https://mablex.store')
    for url in urls:
        if not url['loc'].startswith('http'):
            url['loc'] = base_url + url['loc']
            
    xml = render_to_string('sitemap.xml', {'urls': urls})
    return HttpResponse(xml, content_type='application/xml')
