from shop.models import DeliveryZone, ZoneDeliveryPrice
from decimal import Decimal


def get_product_delivery_info(product, zone=None):
    """
    Get delivery cost info for a product in a specific zone.
    
    Args:
        product: Product instance
        zone: DeliveryZone instance (optional)
    
    Returns:
        dict: Delivery info with cost, estimate, free delivery message
    """
    if not zone:
        # Get default zone (first active)
        zone = DeliveryZone.objects.filter(is_active=True).first()
    
    if not zone:
        return {'available': False, 'message': 'Delivery info not available'}
    
    try:
        zone_price = ZoneDeliveryPrice.objects.get(
            zone=zone,
            category__category_type=product.delivery_category,
            is_active=True
        )
        cost = zone_price.standard_cost
    except ZoneDeliveryPrice.DoesNotExist:
        cost = zone.standard_cost
    
    info = {
        'available': True,
        'zone': zone.name,
        'cost': cost,
        'estimate': zone.get_delivery_estimate(),
        'is_free': False,
        'free_delivery': False,
    }
    
    # Check free delivery eligibility (needs to know cart amount - handled in view)
    if zone.free_delivery_enabled and zone.free_delivery_min_amount:
        info['free_delivery_enabled'] = True
        info['free_delivery_min'] = zone.free_delivery_min_amount
        info['free_message'] = f'Free delivery on orders above GH₵{zone.free_delivery_min_amount}'
    
    return info


def get_all_zones_delivery_info(product):
    """
    Get delivery info for a product across all zones, grouped by region.
    
    Args:
        product: Product instance
    
    Returns:
        list: List of regions with their zones and delivery info
    """
    from shop.models import DeliveryRegion
    from django.db.models import Prefetch
    
    regions = DeliveryRegion.objects.filter(
        is_active=True,
        zones__is_active=True
    ).distinct().order_by('order', 'name').prefetch_related(
        Prefetch('zones', DeliveryZone.objects.filter(is_active=True).order_by('order', 'name'))
    )
    
    result = []
    for region in regions:
        zone_infos = []
        for zone in region.zones.all():
            zone_infos.append({
                'zone': zone,
                'delivery_info': get_product_delivery_info(product, zone)
            })
        
        if zone_infos:
            result.append({
                'region': region,
                'zones': zone_infos
            })
    
    return result
