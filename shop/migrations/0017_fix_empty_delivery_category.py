# Fix duplicate empty category_type in DeliveryCategory

from django.db import migrations


def remove_empty_delivery_categories(apps, schema_editor):
    """Remove any DeliveryCategory records with empty category_type."""
    DeliveryCategory = apps.get_model('shop', 'DeliveryCategory')
    
    # Delete any records with empty or null category_type
    deleted_count = DeliveryCategory.objects.filter(
        category_type__in=['', None]
    ).delete()[0]
    
    if deleted_count > 0:
        print(f"Removed {deleted_count} invalid DeliveryCategory record(s) with empty category_type")


def reverse_func(apps, schema_editor):
    """Reverse migration - no action needed."""
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('shop', '0016_alter_deliverycategory_options_and_more'),
    ]

    operations = [
        migrations.RunPython(remove_empty_delivery_categories, reverse_func),
    ]
