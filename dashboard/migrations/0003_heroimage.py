from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('dashboard', '0002_sitesettings_pwa_background_color_and_more'),
    ]

    operations = [
        migrations.CreateModel(
            name='HeroImage',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('image', models.ImageField(upload_to='site/hero/')),
                ('title', models.CharField(blank=True, help_text='Optional title for the image', max_length=200)),
                ('subtitle', models.CharField(blank=True, help_text='Optional subtitle for the image', max_length=300)),
                ('button_text', models.CharField(blank=True, default='Shop Now', max_length=50)),
                ('button_link', models.CharField(blank=True, default='/shop/', max_length=200)),
                ('is_active', models.BooleanField(default=True)),
                ('order', models.IntegerField(default=0)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('site_settings', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='hero_images', to='dashboard.sitesettings')),
            ],
            options={
                'ordering': ['order', 'created_at'],
                'verbose_name_plural': 'Hero Images',
            },
        ),
    ]
