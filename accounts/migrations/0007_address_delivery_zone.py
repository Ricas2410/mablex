# Generated migration for Address delivery_zone field

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('shop', '0015_free_delivery'),
        ('accounts', '0006_add_preferred_delivery_zone'),
    ]

    operations = [
        migrations.AddField(
            model_name='address',
            name='delivery_zone',
            field=models.ForeignKey(null=True, blank=True, on_delete=django.db.models.deletion.SET_NULL, to='shop.deliveryzone', help_text='Delivery zone associated with this address'),
        ),
        migrations.AlterField(
            model_name='address',
            name='city',
            field=models.CharField(max_length=100, blank=True),
        ),
        migrations.AlterField(
            model_name='address',
            name='region',
            field=models.CharField(max_length=100, blank=True),
        ),
    ]
