from django.urls import path
from . import views

app_name = 'product_monitor'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('settings/', views.settings_view, name='settings'),
    path('run/', views.run_monitor_now, name='run_now'),
    path('add/', views.add_product, name='add_product'),
    path('toggle/<int:pk>/', views.toggle_product, name='toggle_product'),
    path('remove/<int:pk>/', views.remove_product, name='remove_product'),
    path('logs/<int:pk>/', views.product_logs, name='product_logs'),
    path('search/', views.search_products, name='search_products'),
    path('sync/', views.sync_all_products, name='sync_products'),
    path('run-selected/', views.run_selected_monitoring, name='run_selected'),
    path('test-scraper/', views.test_scraper, name='test_scraper'),
    path('progress/', views.get_monitoring_progress, name='get_progress'),
    path('results/', views.monitoring_results, name='monitoring_results'),
]