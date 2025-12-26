"""
Management command to populate the database with sample products.
Usage: python manage.py populate_products
"""

from django.core.management.base import BaseCommand
from django.utils.text import slugify
from shop.models import Category, Product, ProductVariation
from decimal import Decimal
import random


class Command(BaseCommand):
    help = 'Populate database with sample products from common categories'

    def handle(self, *args, **kwargs):
        self.stdout.write(self.style.SUCCESS('Starting product population...'))
        
        # Sample products data organized by category
        products_data = {
            'Electronics': [
                {'name': 'Wireless Earbuds Pro', 'price': 89.99, 'description': 'High-quality wireless earbuds with noise cancellation and long battery life. Perfect for music lovers and professionals.', 'stock': 50},
                {'name': 'Bluetooth Speaker Portable', 'price': 45.50, 'description': 'Waterproof portable Bluetooth speaker with 360° sound. Great for outdoor activities and parties.', 'stock': 35},
                {'name': 'Smart Watch Fitness Tracker', 'price': 129.99, 'description': 'Advanced fitness tracker with heart rate monitor, sleep tracking, and notifications. Stay healthy and connected.', 'stock': 40},
                {'name': 'Phone Power Bank 20000mAh', 'price': 35.00, 'description': 'High-capacity power bank with fast charging. Keep your devices powered all day long.', 'stock': 60},
                {'name': 'USB-C Fast Charger', 'price': 18.99, 'description': 'Universal fast charger compatible with all USB-C devices. Charge faster, save time.', 'stock': 80},
                {'name': 'Wireless Mouse Ergonomic', 'price': 22.50, 'description': 'Comfortable ergonomic wireless mouse with precision tracking. Perfect for work and gaming.', 'stock': 45},
                {'name': 'LED Desk Lamp Adjustable', 'price': 28.99, 'description': 'Modern LED desk lamp with adjustable brightness and color temperature. Eye-friendly lighting.', 'stock': 30},
                {'name': 'Phone Ring Holder Stand', 'price': 8.99, 'description': 'Universal phone ring holder with 360° rotation. Secure grip and convenient stand.', 'stock': 100},
            ],
            
            'Fashion': [
                {'name': 'Cotton T-Shirt Classic', 'price': 15.99, 'description': 'Premium 100% cotton t-shirt. Soft, breathable, and perfect for everyday wear.', 'stock': 100, 'variations': ['S', 'M', 'L', 'XL']},
                {'name': 'Denim Jeans Slim Fit', 'price': 45.00, 'description': 'Stylish slim fit denim jeans. Comfortable stretch fabric with modern design.', 'stock': 60, 'variations': ['28', '30', '32', '34', '36']},
                {'name': 'Sneakers Running Shoes', 'price': 55.99, 'description': 'Lightweight running sneakers with cushioned sole. Perfect for sports and casual wear.', 'stock': 50, 'variations': ['38', '39', '40', '41', '42', '43']},
                {'name': 'Baseball Cap Adjustable', 'price': 12.50, 'description': 'Classic baseball cap with adjustable strap. Protect from sun in style.', 'stock': 80},
                {'name': 'Leather Belt Genuine', 'price': 25.00, 'description': 'Genuine leather belt with durable buckle. Timeless accessory for any outfit.', 'stock': 45},
                {'name': 'Sunglasses UV Protection', 'price': 18.99, 'description': 'Stylish sunglasses with 100% UV protection. Fashion meets function.', 'stock': 70},
                {'name': 'Backpack School Travel', 'price': 35.50, 'description': 'Spacious backpack with multiple compartments. Perfect for school, work, or travel.', 'stock': 40},
                {'name': 'Wristwatch Analog Classic', 'price': 42.00, 'description': 'Elegant analog wristwatch with leather strap. Timeless style for any occasion.', 'stock': 35},
            ],
            
            'Beauty & Personal Care': [
                {'name': 'Moisturizing Face Cream', 'price': 22.99, 'description': 'Hydrating face cream with natural ingredients. Nourish and protect your skin daily.', 'stock': 60},
                {'name': 'Vitamin C Serum Anti-Aging', 'price': 28.50, 'description': 'Powerful vitamin C serum for brighter, younger-looking skin. Reduce dark spots and wrinkles.', 'stock': 45},
                {'name': 'Body Lotion Shea Butter', 'price': 16.99, 'description': 'Rich shea butter body lotion. Deep moisturization for soft, smooth skin.', 'stock': 80},
                {'name': 'Lip Balm SPF 15 Set', 'price': 9.99, 'description': 'Nourishing lip balm set with SPF protection. Keep lips soft and protected.', 'stock': 100},
                {'name': 'Hair Oil Argan Natural', 'price': 19.50, 'description': 'Pure argan oil for hair. Strengthen, shine, and repair damaged hair.', 'stock': 50},
                {'name': 'Face Mask Sheet Pack', 'price': 12.99, 'description': 'Variety pack of hydrating face masks. Spa treatment at home.', 'stock': 70},
                {'name': 'Makeup Brush Set Professional', 'price': 32.00, 'description': 'Complete makeup brush set with premium bristles. Professional results at home.', 'stock': 35},
                {'name': 'Nail Polish Set Colors', 'price': 14.50, 'description': 'Trendy nail polish set with vibrant colors. Long-lasting and chip-resistant.', 'stock': 60},
            ],
            
            'Home & Kitchen': [
                {'name': 'Stainless Steel Water Bottle', 'price': 18.99, 'description': 'Insulated stainless steel water bottle. Keeps drinks cold for 24h, hot for 12h.', 'stock': 70},
                {'name': 'Non-Stick Frying Pan Set', 'price': 38.50, 'description': 'Premium non-stick frying pan set. Easy cooking and cleaning.', 'stock': 40},
                {'name': 'Kitchen Knife Set Sharp', 'price': 45.00, 'description': 'Professional kitchen knife set with storage block. Sharp, durable, essential.', 'stock': 30},
                {'name': 'Microfiber Cleaning Cloths', 'price': 11.99, 'description': 'Pack of microfiber cleaning cloths. Lint-free, reusable, eco-friendly.', 'stock': 90},
                {'name': 'Storage Containers Airtight', 'price': 24.99, 'description': 'Set of airtight storage containers. Keep food fresh longer.', 'stock': 55},
                {'name': 'Cutting Board Bamboo Large', 'price': 16.50, 'description': 'Eco-friendly bamboo cutting board. Durable and gentle on knives.', 'stock': 45},
                {'name': 'Dish Drying Rack Stainless', 'price': 28.00, 'description': 'Rust-proof stainless steel dish rack. Efficient drying and organization.', 'stock': 35},
                {'name': 'Kitchen Scale Digital', 'price': 19.99, 'description': 'Precise digital kitchen scale. Perfect for cooking and baking.', 'stock': 50},
            ],
            
            'Sports & Outdoors': [
                {'name': 'Yoga Mat Non-Slip', 'price': 24.99, 'description': 'Premium non-slip yoga mat with carrying strap. Comfortable and durable.', 'stock': 60},
                {'name': 'Resistance Bands Set', 'price': 16.50, 'description': 'Complete resistance bands set for home workouts. Build strength anywhere.', 'stock': 70},
                {'name': 'Jump Rope Speed Fitness', 'price': 9.99, 'description': 'Adjustable speed jump rope. Great cardio workout tool.', 'stock': 85},
                {'name': 'Water Bottle Sports 1L', 'price': 12.99, 'description': 'BPA-free sports water bottle with flip cap. Stay hydrated during workouts.', 'stock': 80},
                {'name': 'Gym Towel Microfiber', 'price': 8.50, 'description': 'Quick-dry microfiber gym towel. Compact and absorbent.', 'stock': 100},
                {'name': 'Fitness Tracker Band', 'price': 35.00, 'description': 'Activity tracker with step counter and calorie tracker. Monitor your fitness goals.', 'stock': 45},
                {'name': 'Camping Flashlight LED', 'price': 14.99, 'description': 'Powerful LED flashlight with multiple modes. Essential for camping and emergencies.', 'stock': 55},
                {'name': 'Sports Bag Duffel Large', 'price': 32.50, 'description': 'Spacious sports duffel bag with shoe compartment. Perfect for gym and travel.', 'stock': 40},
            ],
            
            'Books & Stationery': [
                {'name': 'Notebook Hardcover A5', 'price': 8.99, 'description': 'Premium hardcover notebook with ruled pages. Perfect for notes and journaling.', 'stock': 120},
                {'name': 'Pen Set Ballpoint 10pcs', 'price': 6.50, 'description': 'Smooth-writing ballpoint pen set. Reliable for everyday use.', 'stock': 150},
                {'name': 'Sticky Notes Colorful Pack', 'price': 5.99, 'description': 'Colorful sticky notes in various sizes. Organize and remember everything.', 'stock': 130},
                {'name': 'Pencil Case Large Capacity', 'price': 9.50, 'description': 'Spacious pencil case with multiple compartments. Keep supplies organized.', 'stock': 90},
                {'name': 'Highlighter Markers Set', 'price': 7.99, 'description': 'Bright highlighter set in assorted colors. Perfect for studying.', 'stock': 110},
                {'name': 'Planner Weekly Organizer', 'price': 12.99, 'description': 'Weekly planner with goal-setting pages. Stay organized and productive.', 'stock': 70},
                {'name': 'Desk Organizer Multi-Section', 'price': 15.50, 'description': 'Multi-section desk organizer. Keep your workspace tidy.', 'stock': 60},
                {'name': 'Calculator Scientific', 'price': 18.99, 'description': 'Scientific calculator for students. Essential for math and science.', 'stock': 50},
            ],
            
            'Toys & Games': [
                {'name': 'Building Blocks Set 500pcs', 'price': 28.99, 'description': 'Creative building blocks set. Develop imagination and motor skills.', 'stock': 45},
                {'name': 'Puzzle Jigsaw 1000 Pieces', 'price': 16.50, 'description': 'Challenging jigsaw puzzle with beautiful artwork. Fun family activity.', 'stock': 40},
                {'name': 'Board Game Family Fun', 'price': 24.99, 'description': 'Exciting board game for the whole family. Hours of entertainment.', 'stock': 35},
                {'name': 'Coloring Book Set Kids', 'price': 9.99, 'description': 'Coloring book set with crayons. Encourage creativity in children.', 'stock': 80},
                {'name': 'Stuffed Animal Teddy Bear', 'price': 18.50, 'description': 'Soft and cuddly teddy bear. Perfect gift for kids.', 'stock': 60},
                {'name': 'Remote Control Car Racing', 'price': 35.00, 'description': 'Fast remote control racing car. Exciting toy for kids and adults.', 'stock': 30},
                {'name': 'Play Dough Set Colors', 'price': 12.99, 'description': 'Non-toxic play dough in vibrant colors. Safe creative play.', 'stock': 70},
                {'name': 'Action Figure Superhero', 'price': 14.50, 'description': 'Detailed superhero action figure. Collectible and playable.', 'stock': 55},
            ],
            
            'Baby Products': [
                {'name': 'Baby Bottle Set BPA-Free', 'price': 22.99, 'description': 'Safe BPA-free baby bottles with anti-colic design. Essential for feeding.', 'stock': 50},
                {'name': 'Diaper Bag Organizer', 'price': 32.50, 'description': 'Spacious diaper bag with multiple pockets. Everything you need on the go.', 'stock': 40},
                {'name': 'Baby Wipes Sensitive 3-Pack', 'price': 15.99, 'description': 'Gentle baby wipes for sensitive skin. Hypoallergenic and fragrance-free.', 'stock': 80},
                {'name': 'Pacifier Set Orthodontic', 'price': 9.99, 'description': 'Orthodontic pacifiers for healthy oral development. Safe and soothing.', 'stock': 90},
                {'name': 'Baby Blanket Soft Cotton', 'price': 18.50, 'description': 'Ultra-soft cotton baby blanket. Gentle on delicate skin.', 'stock': 60},
                {'name': 'Teething Toys Safe Silicone', 'price': 11.99, 'description': 'Safe silicone teething toys. Soothe sore gums naturally.', 'stock': 75},
                {'name': 'Baby Shampoo Gentle Formula', 'price': 12.50, 'description': 'Tear-free baby shampoo with natural ingredients. Gentle cleansing.', 'stock': 70},
                {'name': 'Baby Monitor Audio', 'price': 45.00, 'description': 'Reliable baby monitor with clear audio. Peace of mind for parents.', 'stock': 30},
            ],
        }
        
        # Create or get categories and add products
        total_created = 0
        
        for category_name, products in products_data.items():
            # Get or create category
            category, created = Category.objects.get_or_create(
                name=category_name,
                defaults={
                    'slug': slugify(category_name),
                    'description': f'Discover quality {category_name.lower()} at affordable prices. Shop the best deals on {category_name.lower()} with fast delivery across Ghana.',
                    'is_active': True,
                }
            )
            
            if created:
                self.stdout.write(self.style.SUCCESS(f'Created category: {category_name}'))
            
            # Add products to category
            for product_data in products:
                # Check if product already exists
                if Product.objects.filter(name=product_data['name']).exists():
                    continue
                
                # Create product
                price = Decimal(str(product_data['price']))
                # Randomly add discount to some products
                compare_at_price = None
                if random.random() > 0.7:  # 30% chance of discount
                    discount_percent = random.choice([5, 10, 15, 20, 25])
                    compare_at_price = price * Decimal('1.' + str(discount_percent).zfill(2))
                
                # Generate unique SKU
                sku = f"MBX-{category_name[:3].upper()}-{random.randint(1000, 9999)}"
                
                product = Product.objects.create(
                    name=product_data['name'],
                    slug=slugify(product_data['name']),
                    sku=sku,
                    category=category,
                    description=product_data['description'],
                    price=price,
                    compare_at_price=compare_at_price,
                    stock=product_data['stock'],
                    is_active=True,
                    track_inventory=True,
                    is_featured=random.choice([True, False]),  # Randomly feature some products
                )
                
                # Add variations if specified
                if 'variations' in product_data:
                    for size_value in product_data['variations']:
                        ProductVariation.objects.create(
                            product=product,
                            size=size_value,
                            stock=random.randint(5, 20),
                            is_active=True,
                        )
                
                total_created += 1
                self.stdout.write(f'  Created: {product.name}')
        
        self.stdout.write(self.style.SUCCESS(f'\n✅ Successfully created {total_created} products!'))
        self.stdout.write(self.style.SUCCESS('Products are ready to be displayed on the site.'))
        self.stdout.write(self.style.WARNING('\n⚠️  Note: Product images need to be uploaded manually via the admin panel.'))
