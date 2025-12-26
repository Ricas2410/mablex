from .models import SiteSettings


def site_settings(request):
    """Make site settings available to all templates."""
    try:
        settings = SiteSettings.get_settings()
        # Ensure we always return a settings object, even if database query fails
        if settings is None:
            settings, created = SiteSettings.objects.get_or_create(pk=1)
    except Exception as e:
        # Return defaults if database not ready
        print(f"Error in site_settings context processor: {e}")
        # Return a simple object with default values to prevent template errors
        class DefaultSiteSettings:
            def __getattr__(self, name):
                return None
        settings = DefaultSiteSettings()

    return {
        'site_settings': settings,
    }


def dashboard_context(request):
    """Provide common context for dashboard templates."""
    # Only provide dashboard-specific context for dashboard URLs
    # Don't override nav_categories - let shop.context_processors handle it
    if request.path.startswith('/dashboard/'):
        return {
            'is_dashboard': True,
        }
    
    return {}
