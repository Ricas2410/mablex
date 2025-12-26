from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('shop', '0014_add_delivery_category_pricing'),
    ]

    operations = [
        migrations.AddField(
            model_name='deliveryzone',
            name='free_delivery_enabled',
            field=models.BooleanField(default=False, help_text='Enable free delivery for this zone when minimum order is met'),
        ),
        migrations.AddField(
            model_name='deliveryzone',
            name='free_delivery_min_amount',
            field=models.DecimalField(blank=True, decimal_places=2, help_text='Minimum cart amount to qualify for free delivery', max_digits=10, null=True),
        ),
    ]
