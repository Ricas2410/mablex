"""
Custom middleware for Mablex Store.
Includes rate limiting, security headers, request tracking, and 301 redirects.
"""
from django.core.cache import cache
from django.http import JsonResponse, HttpResponseForbidden, HttpResponsePermanentRedirect
from django.conf import settings
import time
import hashlib
import re


class CanonicalDomainRedirectMiddleware:
    """
    Redirect www and non-www URLs to canonical domain to avoid duplicate content.
    Also ensure HTTPS and redirect HTTP to HTTPS in production.
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # Get the canonical domain from settings
        canonical_domain = settings.CANONICAL_DOMAIN if hasattr(settings, 'CANONICAL_DOMAIN') else 'https://mablex.store'
        
        # Get the host and scheme
        host = request.get_host().lower()
        
        # Check for X-Forwarded-Proto header (set by proxy/load balancer)
        forwarded_proto = request.META.get('HTTP_X_FORWARDED_PROTO')
        if forwarded_proto:
            scheme = forwarded_proto
        else:
            scheme = 'https' if request.is_secure() else 'http'
            
        current_url = f"{scheme}://{host}{request.get_full_path()}"
        
        # Extract canonical host (remove www if present)
        canonical_host = canonical_domain.replace('https://', '').replace('http://', '').rstrip('/')
        
        # Check if redirect is needed
        redirect_needed = False
        
        # Check if host is an IP address (IPv4/IPv6/Port) - used for health checks
        is_ip = re.match(r'^[\d.:]+$', host)

        # Note: Fly.io handles HTTP to HTTPS redirection with force_https = true
        # So we only need to handle www to non-www redirection
        
        # Redirect www to non-www or vice versa based on canonical domain
        # But only if we're not already on the correct domain
        if settings.IS_PRODUCTION and host != canonical_host and not is_ip:
            # Ensure we use HTTPS for the redirect
            scheme = 'https'
            new_url = f"{scheme}://{canonical_host}{request.get_full_path()}"
            # Prevent redirect loop - don't redirect to the same URL
            if new_url != current_url:
                return HttpResponsePermanentRedirect(new_url)
        
        return self.get_response(request)


class RateLimitMiddleware:
    """
    Simple rate limiting middleware using Django's cache.
    Limits requests per IP address for sensitive endpoints.
    """
    
    # Rate limit configurations: (requests, seconds)
    RATE_LIMITS = {
        '/accounts/login/': (5, 60),          # 5 requests per minute
        '/accounts/signup/': (3, 60),          # 3 requests per minute
        '/accounts/password/reset/': (3, 300), # 3 requests per 5 minutes
        '/api/search/autocomplete/': (30, 60), # 30 requests per minute
        '/cart/add/': (20, 60),                # 20 requests per minute
        '/checkout/': (10, 60),                # 10 requests per minute
        '/newsletter/subscribe/': (3, 60),     # 3 requests per minute
    }
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # Skip rate limiting for staff/superusers
        if hasattr(request, 'user') and request.user.is_authenticated:
            if request.user.is_staff or request.user.is_superuser:
                return self.get_response(request)
        
        # Check rate limits for configured paths
        for path_prefix, (max_requests, window) in self.RATE_LIMITS.items():
            if request.path.startswith(path_prefix):
                if not self._check_rate_limit(request, path_prefix, max_requests, window):
                    return self._rate_limit_response(request)
                break
        
        return self.get_response(request)
    
    def _get_client_ip(self, request):
        """Get client IP, considering proxy headers."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR', '0.0.0.0')
        return ip
    
    def _get_cache_key(self, request, path_prefix):
        """Generate unique cache key for rate limiting."""
        ip = self._get_client_ip(request)
        key = f"ratelimit:{path_prefix}:{ip}"
        return hashlib.md5(key.encode()).hexdigest()
    
    def _check_rate_limit(self, request, path_prefix, max_requests, window):
        """Check if request is within rate limit."""
        cache_key = self._get_cache_key(request, path_prefix)
        
        # Get current request count
        request_data = cache.get(cache_key)
        
        if request_data is None:
            # First request in window
            cache.set(cache_key, {'count': 1, 'start': time.time()}, window)
            return True
        
        count = request_data.get('count', 0)
        start = request_data.get('start', time.time())
        
        # Check if window has expired
        if time.time() - start > window:
            cache.set(cache_key, {'count': 1, 'start': time.time()}, window)
            return True
        
        # Increment count
        if count >= max_requests:
            return False
        
        request_data['count'] = count + 1
        cache.set(cache_key, request_data, window)
        return True
    
    def _rate_limit_response(self, request):
        """Return rate limit exceeded response."""
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'error': 'Rate limit exceeded. Please try again later.',
                'status': 'rate_limited'
            }, status=429)
        
        return HttpResponseForbidden(
            '<h1>Too Many Requests</h1>'
            '<p>You have exceeded the rate limit. Please wait a moment and try again.</p>'
        )


class SecurityHeadersMiddleware:
    """
    Add security headers to all responses.
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        response = self.get_response(request)
        
        # Security headers
        response['X-Content-Type-Options'] = 'nosniff'
        response['X-Frame-Options'] = 'DENY'
        response['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        
        # Permissions Policy
        response['Permissions-Policy'] = (
            'accelerometer=(), camera=(), geolocation=(), gyroscope=(), '
            'magnetometer=(), microphone=(), payment=(), usb=()'
        )
        
        return response


class RequestTrackingMiddleware:
    """
    Track suspicious requests and potential attacks.
    """
    
    SUSPICIOUS_PATTERNS = [
        '../', '..\\',  # Path traversal
        '<script', '</script',  # XSS attempts
        'SELECT ', 'UNION ', 'DROP ',  # SQL injection
        'javascript:', 'vbscript:',  # Script injection
    ]
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # Check for suspicious patterns in request
        if self._is_suspicious(request):
            self._log_suspicious_request(request)
            # Don't block, just log for now
        
        return self.get_response(request)
    
    def _is_suspicious(self, request):
        """Check if request contains suspicious patterns."""
        # Check URL
        full_path = request.get_full_path().upper()
        for pattern in self.SUSPICIOUS_PATTERNS:
            if pattern.upper() in full_path:
                return True
        
        # Check POST data
        if request.method == 'POST':
            for key, value in request.POST.items():
                if isinstance(value, str):
                    for pattern in self.SUSPICIOUS_PATTERNS:
                        if pattern.upper() in value.upper():
                            return True
        
        return False
    
    def _log_suspicious_request(self, request):
        """Log suspicious request for review."""
        import logging
        logger = logging.getLogger('security')
        
        ip = request.META.get('HTTP_X_FORWARDED_FOR', request.META.get('REMOTE_ADDR'))
        logger.warning(
            f"Suspicious request detected - IP: {ip}, "
            f"Path: {request.path}, Method: {request.method}, "
            f"User-Agent: {request.META.get('HTTP_USER_AGENT', 'Unknown')}"
        )
class VisitorTrackingMiddleware:
    """
    Middleware to track page views and product views.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        
        # Only track successful GET requests for non-admin/static/media paths
        if (request.method == 'GET' and 
            response.status_code == 200 and 
            not request.path.startswith('/admin/') and 
            not request.path.startswith('/dashboard/') and 
            not request.path.startswith('/static/') and 
            not request.path.startswith('/media/')):
            
            try:
                from dashboard.models import PageView
                from shop.models import Product
                import re
                
                # Get IP
                x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
                if x_forwarded_for:
                    ip = x_forwarded_for.split(',')[0].strip()
                else:
                    ip = request.META.get('REMOTE_ADDR', '0.0.0.0')
                
                # Identify product from URL
                # Example path: /shop/product/some-slug/
                product = None
                product_match = re.search(r'^/shop/product/([^/]+)/$', request.path)
                if product_match:
                    slug = product_match.group(1)
                    product = Product.objects.filter(slug=slug).first()
                    # Also increment legacy views_count
                    if product:
                        product.views_count = (product.views_count or 0) + 1
                        product.save(update_fields=['views_count'])

                PageView.objects.create(
                    path=request.path,
                    user=request.user if request.user.is_authenticated else None,
                    session_key=request.session.session_key,
                    ip_address=ip,
                    user_agent=request.META.get('HTTP_USER_AGENT', '')[:500],
                    referrer=request.META.get('HTTP_REFERER', '')[:500],
                    product=product
                )
            except Exception as e:
                # Log but don't break the request
                import logging
                logger = logging.getLogger(__name__)
                logger.error(f"Error in VisitorTrackingMiddleware: {e}")
                
        return response
