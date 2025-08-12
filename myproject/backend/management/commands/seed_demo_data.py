"""
Django management command to seed demo data for testing graphs and analytics.
"""
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils.text import slugify
from django.utils import timezone
from decimal import Decimal
import random
from datetime import timedelta
from backend.models import Category, Product, Customer, Order, OrderItem, StoreSettings, PaymentSettings, ShippingMethod, TaxRule, ThemeSettings


class Command(BaseCommand):
    help = 'Seeds demo data for testing graphs and analytics'

    def add_arguments(self, parser):
        parser.add_argument(
            '--products',
            type=int,
            default=20,
            help='Number of products to create (default: 20)'
        )
        parser.add_argument(
            '--customers',
            type=int,
            default=15,
            help='Number of customers to create (default: 15)'
        )
        parser.add_argument(
            '--orders',
            type=int,
            default=30,
            help='Number of orders to create (default: 30)'
        )

    def handle(self, *args, **options):
        self.stdout.write('🌱 Starting demo data seeding...')
        
        # Create categories if they don't exist
        categories = self._create_categories()
        
        # Create products
        products = self._create_products(categories, options['products'])
        
        # Create customers
        customers = self._create_customers(options['customers'])
        
        # Create orders with order items
        orders = self._create_orders(customers, products, options['orders'])
        
        # Create store settings
        self._create_store_settings()
        
        self.stdout.write(
            self.style.SUCCESS(
                f'✅ Demo data created successfully!\n'
                f'📊 Categories: {len(categories)}\n'
                f'📦 Products: {len(products)}\n'
                f'👥 Customers: {len(customers)}\n'
                f'🛒 Orders: {len(orders)}\n'
                f'💰 Total Revenue: ${sum(order.total for order in orders):.2f}'
            )
        )
        self.stdout.write('🎯 Now you can see graphs and analytics in the admin dashboard!')

    def _create_categories(self):
        """Create product categories."""
        categories_data = [
            {"name": "Electronics", "description": "Latest electronic gadgets and devices"},
            {"name": "Clothing", "description": "Fashion and apparel for all ages"},
            {"name": "Home & Garden", "description": "Home improvement and garden supplies"},
            {"name": "Sports & Outdoors", "description": "Sports equipment and outdoor gear"},
            {"name": "Books & Media", "description": "Books, movies, and digital media"},
            {"name": "Health & Beauty", "description": "Health products and beauty supplies"},
        ]
        
        categories = []
        for data in categories_data:
            category, created = Category.objects.get_or_create(
                name=data["name"],
                defaults={
                    "slug": slugify(data["name"]),
                    "description": data["description"],
                    "is_active": True
                }
            )
            categories.append(category)
            if created:
                self.stdout.write(f'  ✅ Created category: {category.name}')
        
        return categories

    def _create_products(self, categories, count):
        """Create sample products."""
        product_names = [
            "Wireless Bluetooth Headphones", "Smartphone Case", "Laptop Stand",
            "Cotton T-Shirt", "Denim Jeans", "Running Shoes", "Winter Jacket",
            "Garden Tool Set", "LED Desk Lamp", "Kitchen Blender", "Yoga Mat",
            "Basketball", "Tennis Racket", "Hiking Boots", "Camping Tent",
            "Programming Book", "Wireless Mouse", "USB Cable", "Power Bank",
            "Bluetooth Speaker", "Fitness Tracker", "Coffee Maker", "Air Purifier",
            "Digital Camera", "Gaming Controller", "Wireless Keyboard", "Monitor Stand",
            "Phone Charger", "Car Phone Mount", "Portable Fan"
        ]
        
        products = []
        for i in range(min(count, len(product_names))):
            category = random.choice(categories)
            name = product_names[i]
            # Reduced price range from $10-500 to $5-50 for more realistic totals
            price = Decimal(random.uniform(5.00, 50.00)).quantize(Decimal('0.01'))
            stock = random.randint(0, 100)
            
            product = Product.objects.create(
                name=name,
                slug=slugify(f"{name}-{i}"),
                category=category,
                sku=f"SKU-{i+1:04d}",
                price=price,
                stock=stock,
                description=f"High-quality {name.lower()} for your needs.",
                is_active=True
            )
            products.append(product)
        
        self.stdout.write(f'  ✅ Created {len(products)} products')
        return products

    def _create_customers(self, count):
        """Create sample customers."""
        first_names = ["John", "Jane", "Mike", "Sarah", "David", "Lisa", "Tom", "Emma", "Chris", "Anna"]
        last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis", "Rodriguez", "Martinez"]
        
        customers = []
        for i in range(count):
            first_name = random.choice(first_names)
            last_name = random.choice(last_names)
            email = f"{first_name.lower()}.{last_name.lower()}{i}@example.com"
            
            customer = Customer.objects.create(
                first_name=first_name,
                last_name=last_name,
                email=email,
                phone=f"+1-555-{random.randint(100, 999)}-{random.randint(1000, 9999)}"
            )
            customers.append(customer)
        
        self.stdout.write(f'  ✅ Created {len(customers)} customers')
        return customers

    def _create_orders(self, customers, products, count):
        """Create sample orders with order items."""
        order_statuses = ['pending', 'shipped', 'delivered', 'cancelled']
        payment_statuses = ['pending', 'paid', 'refunded']
        
        orders = []
        for i in range(count):
            customer = random.choice(customers)
            status = random.choice(order_statuses)
            payment_status = random.choice(payment_statuses)
            
            # Create order
            order = Order.objects.create(
                order_number=f"ORD-{i+1:06d}",
                customer=customer,
                status=status,
                payment_status=payment_status,
                payment_method=random.choice(['credit_card', 'paypal', 'cod']),
                total=Decimal('0.00'),
                shipping_name=f"{customer.first_name} {customer.last_name}",
                shipping_address1=f"{random.randint(100, 9999)} Main St",
                shipping_city=random.choice(['New York', 'Los Angeles', 'Chicago', 'Houston', 'Phoenix']),
                shipping_state=random.choice(['NY', 'CA', 'IL', 'TX', 'AZ']),
                shipping_postal_code=f"{random.randint(10000, 99999)}",
                shipping_country="USA",
                shipping_phone=customer.phone,
                shipping_method="Standard Shipping"
            )
            
            # Create order items
            num_items = random.randint(1, 3)  # Reduced from 1-4 to 1-3 items
            order_total = Decimal('0.00')
            
            for _ in range(num_items):
                product = random.choice(products)
                quantity = random.randint(1, 2)  # Reduced from 1-3 to 1-2 quantity
                unit_price = product.price
                item_total = unit_price * quantity
                order_total += item_total
                
                OrderItem.objects.create(
                    order=order,
                    product=product,
                    quantity=quantity,
                    unit_price=unit_price
                )
            
            # Update order total
            order.total = order_total
            order.save()
            
            # Set random dates for order history
            days_ago = random.randint(0, 90)
            order.created_at = timezone.now() - timedelta(days=days_ago)
            order.save()
            
            orders.append(order)
        
        self.stdout.write(f'  ✅ Created {len(orders)} orders')
        return orders

    def _create_store_settings(self):
        """Create store settings."""
        store_settings, created = StoreSettings.objects.get_or_create(
            defaults={
                'name': 'Demo E-commerce Store',
                'email': 'info@demo-store.com',
                'phone': '+1-555-123-4567',
                'address': '123 Commerce St, Business City, BC 12345',
                'city': 'Business City',
                'country': 'USA'
            }
        )
        
        if created:
            self.stdout.write('  ✅ Created store settings')
        
        # Create payment settings
        payment_settings, created = PaymentSettings.objects.get_or_create(
            defaults={
                'stripe_enabled': True,
                'paypal_enabled': True,
                'cod_enabled': True
            }
        )
        
        if created:
            self.stdout.write('  ✅ Created payment settings')
        
        # Create shipping methods
        shipping_methods = [
            {'name': 'Standard Shipping', 'flat_rate': Decimal('5.99')},
            {'name': 'Express Shipping', 'flat_rate': Decimal('12.99')},
            {'name': 'Free Shipping', 'flat_rate': Decimal('0.00')},
        ]
        
        for method_data in shipping_methods:
            ShippingMethod.objects.get_or_create(
                name=method_data['name'],
                defaults={
                    'flat_rate': method_data['flat_rate'],
                    'is_active': True
                }
            )
        
        self.stdout.write('  ✅ Created shipping methods')
        
        # Create tax rules
        tax_rules = [
            {'name': 'Standard Tax', 'country': 'USA', 'rate_percent': Decimal('8.5')},
            {'name': 'California Tax', 'country': 'USA', 'state': 'CA', 'rate_percent': Decimal('7.25')},
        ]
        
        for tax_data in tax_rules:
            TaxRule.objects.get_or_create(
                name=tax_data['name'],
                defaults={
                    'country': tax_data['country'],
                    'state': tax_data.get('state', ''),
                    'rate_percent': tax_data['rate_percent'],
                    'is_active': True
                }
            )
        
        self.stdout.write('  ✅ Created tax rules')
        
        # Create theme settings
        theme_settings, created = ThemeSettings.objects.get_or_create(
            defaults={
                'primary_color': '#3b82f6',
                'accent_color': '#22c55e',
                'background_color': '#0f1115',
                'surface_color': '#111827',
                'text_color': '#e5e7eb'
            }
        )
        
        if created:
            self.stdout.write('  ✅ Created theme settings')
