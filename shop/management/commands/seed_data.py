from django.core.management.base import BaseCommand
from django.utils.text import slugify
from shop.models import Category, Brand, Product, Banner
from decimal import Decimal
import random


class Command(BaseCommand):
    help = 'Seed the database with sample data'

    def handle(self, *args, **options):
        self.stdout.write('Seeding database...')
        
        self.create_categories()
        self.create_brands()
        self.create_products()
        self.create_banners()
        
        self.stdout.write(self.style.SUCCESS('Database seeded successfully!'))

    def create_categories(self):
        categories_data = [
            {'name': 'Perfumes', 'category_type': 'perfumes', 'order': 1},
            {'name': 'Body Creams & Lotions', 'category_type': 'creams', 'order': 2},
            {'name': 'Clothing', 'category_type': 'clothes', 'order': 3},
            {'name': 'Footwear', 'category_type': 'footwear', 'order': 4},
            {'name': 'Bags & Accessories', 'category_type': 'bags', 'order': 5},
            {'name': 'Skincare', 'category_type': 'creams', 'order': 6},
        ]
        
        for cat_data in categories_data:
            Category.objects.get_or_create(
                slug=slugify(cat_data['name']),
                defaults={
                    'name': cat_data['name'],
                    'category_type': cat_data['category_type'],
                    'order': cat_data['order'],
                    'is_active': True
                }
            )
        
        self.stdout.write(f'Created {len(categories_data)} categories')

    def create_brands(self):
        brands = ['Chanel', 'Dior', 'Gucci', 'Versace', 'Tom Ford', 'Nivea', 'Shea Moisture', 'Nike', 'Adidas', 'Zara']
        
        for brand_name in brands:
            Brand.objects.get_or_create(
                slug=slugify(brand_name),
                defaults={
                    'name': brand_name,
                    'is_active': True
                }
            )
        
        self.stdout.write(f'Created {len(brands)} brands')

    def create_products(self):
        categories = Category.objects.all()
        brands = Brand.objects.all()
        
        if not categories.exists():
            self.stdout.write(self.style.WARNING('No categories found. Run seed_data again.'))
            return
        
        products_data = [
            # Perfumes
            {'name': 'Bleu de Chanel', 'category': 'perfumes', 'price': 450, 'brand': 'Chanel'},
            {'name': 'Dior Sauvage', 'category': 'perfumes', 'price': 520, 'brand': 'Dior'},
            {'name': 'Versace Eros', 'category': 'perfumes', 'price': 380, 'brand': 'Versace'},
            {'name': 'Tom Ford Oud Wood', 'category': 'perfumes', 'price': 890, 'brand': 'Tom Ford'},
            {'name': 'Gucci Guilty', 'category': 'perfumes', 'price': 420, 'brand': 'Gucci'},
            
            # Body Creams
            {'name': 'Nivea Body Lotion', 'category': 'creams', 'price': 45, 'brand': 'Nivea'},
            {'name': 'Shea Moisture Body Cream', 'category': 'creams', 'price': 78, 'brand': 'Shea Moisture'},
            {'name': 'Nivea Cocoa Butter', 'category': 'creams', 'price': 55, 'brand': 'Nivea'},
            
            # Clothing
            {'name': 'Classic Polo Shirt', 'category': 'clothes', 'price': 120, 'brand': 'Zara'},
            {'name': 'Slim Fit Jeans', 'category': 'clothes', 'price': 180, 'brand': 'Zara'},
            {'name': 'Summer Dress', 'category': 'clothes', 'price': 250, 'brand': 'Zara'},
            
            # Footwear
            {'name': 'Nike Air Max', 'category': 'footwear', 'price': 650, 'brand': 'Nike'},
            {'name': 'Adidas Ultraboost', 'category': 'footwear', 'price': 720, 'brand': 'Adidas'},
            {'name': 'Classic Leather Loafers', 'category': 'footwear', 'price': 380, 'brand': None},
        ]
        
        created = 0
        for prod_data in products_data:
            category = categories.filter(category_type=prod_data['category']).first()
            brand = brands.filter(name=prod_data['brand']).first() if prod_data['brand'] else None
            
            if category:
                sku = f"MBX-{slugify(prod_data['name'])[:10].upper()}-{random.randint(1000, 9999)}"
                
                product, is_new = Product.objects.get_or_create(
                    slug=slugify(prod_data['name']),
                    defaults={
                        'name': prod_data['name'],
                        'sku': sku,
                        'category': category,
                        'brand': brand,
                        'price': Decimal(prod_data['price']),
                        'compare_at_price': Decimal(prod_data['price'] * 1.2) if random.random() > 0.5 else None,
                        'stock': random.randint(10, 100),
                        'description': f"Premium quality {prod_data['name']}. Perfect for any occasion.",
                        'short_description': f"High-quality {prod_data['name']} from our collection.",
                        'is_active': True,
                        'is_featured': random.random() > 0.6,
                        'is_trending': random.random() > 0.7,
                        'gender': random.choice(['men', 'women', 'unisex']),
                    }
                )
                if is_new:
                    created += 1
        
        self.stdout.write(f'Created {created} products')

    def create_banners(self):
        banners_data = [
            {
                'title': 'Discover Quality. Shop Smart.',
                'subtitle': 'Explore premium perfumes, beauty essentials, fashionwear, and more.',
                'button_text': 'Shop Now',
                'link': '/shop/',
                'order': 1
            },
            {
                'title': 'New Arrivals',
                'subtitle': 'Check out the latest additions to our collection.',
                'button_text': 'View Collection',
                'link': '/shop/?sort=-created_at',
                'order': 2
            },
        ]
        
        for banner_data in banners_data:
            Banner.objects.get_or_create(
                title=banner_data['title'],
                defaults={
                    'subtitle': banner_data['subtitle'],
                    'button_text': banner_data['button_text'],
                    'link': banner_data['link'],
                    'order': banner_data['order'],
                    'is_active': True
                }
            )
        
        self.stdout.write(f'Created {len(banners_data)} banners')
