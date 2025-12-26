from django.shortcuts import render
from django.template.loader import render_to_string
from django.http import HttpResponse
from dashboard.context_processors import site_settings


def custom_500_view(request):
    """
    Custom 500 error handler that includes site_settings context.
    """
    try:
        # Get site settings context
        context = site_settings(request)
        return render(request, '500.html', context, status=500)
    except Exception:
        # If even this fails, return a minimal response
        return HttpResponse(
            """
            <!DOCTYPE html>
            <html>
            <head>
                <title>Server Error - Mablex Store</title>
                <style>
                    body { font-family: Arial, sans-serif; text-align: center; padding: 50px; }
                    h1 { color: #F59E0B; }
                </style>
            </head>
            <body>
                <h1>500 Server Error</h1>
                <p>Something went wrong. Please try again later.</p>
                <a href="/">Go Home</a>
            </body>
            </html>
            """,
            status=500
        )


def custom_404_view(request, exception):
    """
    Custom 404 error handler that includes site_settings context.
    """
    try:
        # Get site settings context
        context = site_settings(request)
        context['exception'] = exception
        return render(request, '404.html', context, status=404)
    except Exception:
        # If even this fails, return a minimal response
        return HttpResponse(
            """
            <!DOCTYPE html>
            <html>
            <head>
                <title>Page Not Found - Mablex Store</title>
                <style>
                    body { font-family: Arial, sans-serif; text-align: center; padding: 50px; }
                    h1 { color: #F59E0B; }
                </style>
            </head>
            <body>
                <h1>404 Page Not Found</h1>
                <p>The page you're looking for doesn't exist.</p>
                <a href="/">Go Home</a>
            </body>
            </html>
            """,
            status=404
        )
