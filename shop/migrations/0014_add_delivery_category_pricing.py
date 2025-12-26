# Generated migration for delivery category and pricing

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('shop', '0013_deliveryregion_alter_deliveryzone_options_and_more'),
    ]

    operations = [
        # Add delivery_category field to Product
        migrations.AddField(
            model_name='product',
            name='delivery_category',
            field=models.CharField(
                choices=[
                    ('small', 'Small (shoes, dresses, phones)'),
                    ('medium', 'Medium (microwaves, fans)'),
                    ('large', 'Large (fridges, washing machines)')
                ],
                default='small',
                help_text='Product size category for delivery cost calculation',
                max_length=10
            ),
        ),
        # Create DeliveryCategory model
        migrations.CreateModel(
            name='DeliveryCategory',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('category_type', models.CharField(choices=[('small', 'Small'), ('medium', 'Medium'), ('large', 'Large')], max_length=10, unique=True)),
                ('name', models.CharField(max_length=100)),
                ('description', models.TextField(blank=True, help_text='Examples of products in this category')),
            ],
            options={
                'verbose_name_plural': 'Delivery Categories',
            },
        ),
        # Create ZoneDeliveryPrice model
        migrations.CreateModel(
            name='ZoneDeliveryPrice',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('standard_cost', models.DecimalField(decimal_places=2, help_text='Standard delivery cost for this zone + category combination', max_digits=10)),
                ('express_cost', models.DecimalField(blank=True, decimal_places=2, help_text='Express delivery cost (optional, if different from zone default)', max_digits=10, null=True)),
                ('standard_min_days', models.PositiveIntegerField(blank=True, help_text='Min days for standard delivery (leave blank to use zone default)', null=True)),
                ('standard_max_days', models.PositiveIntegerField(blank=True, help_text='Max days for standard delivery (leave blank to use zone default)', null=True)),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('category', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='zone_prices', to='shop.deliverycategory')),
                ('zone', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='category_prices', to='shop.deliveryzone')),
            ],
            options={
                'verbose_name_plural': 'Zone Delivery Prices',
            },
        ),
        # Add unique constraint
        migrations.AddConstraint(
            model_name='zonedeliveryprice',
            constraint=models.UniqueConstraint(fields=['zone', 'category'], name='unique_zone_category'),
        ),
    ]
