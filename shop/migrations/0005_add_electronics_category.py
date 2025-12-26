from django.db import migrations


def add_electronics_categories(apps, schema_editor):
    Category = apps.get_model('shop', 'Category')
    
    # Create main Electronics category
    electronics, created = Category.objects.get_or_create(
        slug='electronics',
        defaults={
            'name': 'Electronics',
            'category_type': 'electronics',
            'description': 'Shop the latest electronics including phones, laptops, computers, and accessories.',
            'is_active': True,
            'order': 5,
        }
    )
    
    # Create subcategories
    subcategories = [
        {
            'name': 'Phones & Smartphones',
            'slug': 'phones-smartphones',
            'description': 'Latest smartphones, feature phones, and mobile accessories.',
            'order': 1,
        },
        {
            'name': 'Laptops & Computers',
            'slug': 'laptops-computers',
            'description': 'Laptops, desktop computers, and computing accessories.',
            'order': 2,
        },
        {
            'name': 'Tablets',
            'slug': 'tablets',
            'description': 'Tablets and tablet accessories.',
            'order': 3,
        },
        {
            'name': 'Audio & Headphones',
            'slug': 'audio-headphones',
            'description': 'Headphones, earbuds, speakers, and audio equipment.',
            'order': 4,
        },
        {
            'name': 'Cameras & Photography',
            'slug': 'cameras-photography',
            'description': 'Digital cameras, action cameras, and photography gear.',
            'order': 5,
        },
        {
            'name': 'Gaming',
            'slug': 'gaming',
            'description': 'Gaming consoles, controllers, and gaming accessories.',
            'order': 6,
        },
        {
            'name': 'Wearables',
            'slug': 'wearables',
            'description': 'Smartwatches, fitness trackers, and wearable tech.',
            'order': 7,
        },
        {
            'name': 'Electronic Accessories',
            'slug': 'electronic-accessories',
            'description': 'Chargers, cables, cases, and other electronic accessories.',
            'order': 8,
        },
    ]
    
    for subcat in subcategories:
        Category.objects.get_or_create(
            slug=subcat['slug'],
            defaults={
                'name': subcat['name'],
                'category_type': 'electronics',
                'parent': electronics,
                'description': subcat['description'],
                'is_active': True,
                'order': subcat['order'],
            }
        )


def remove_electronics_categories(apps, schema_editor):
    Category = apps.get_model('shop', 'Category')
    # Remove subcategories first, then parent
    Category.objects.filter(parent__slug='electronics').delete()
    Category.objects.filter(slug='electronics').delete()


class Migration(migrations.Migration):

    dependencies = [
        ('shop', '0004_giftcard_giftcardtransaction'),
    ]

    operations = [
        migrations.RunPython(add_electronics_categories, remove_electronics_categories),
    ]
