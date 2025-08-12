from django.db import models


class Category(models.Model):
    name = models.CharField(max_length=120, unique=True, db_index=True)
    slug = models.SlugField(max_length=140, unique=True, db_index=True)
    description = models.TextField(blank=True)
    parent = models.ForeignKey('self', null=True, blank=True, on_delete=models.CASCADE, related_name='children')
    image = models.ImageField(upload_to='categories/%Y/%m/', blank=True)
    sort_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['parent__id', 'sort_order', 'name']

    def __str__(self) -> str:
        return self.name


class Product(models.Model):
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='products', db_index=True)
    sku = models.CharField(max_length=64, unique=True, db_index=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.PositiveIntegerField(default=0)
    description = models.TextField(blank=True)
    views = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self) -> str:
        return self.name


class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='products/%Y/%m/')
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['sort_order', 'id']


class Order(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('shipped', 'Shipped'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
        # legacy/compat
        ('paid', 'Paid'),
        ('completed', 'Completed'),
    ]

    PAYMENT_STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('refunded', 'Refunded'),
    ]

    order_number = models.CharField(max_length=32, unique=True, db_index=True)
    customer = models.ForeignKey('Customer', on_delete=models.PROTECT, related_name='orders', null=True, blank=True, db_index=True)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default='pending', db_index=True)
    payment_status = models.CharField(max_length=16, choices=PAYMENT_STATUS_CHOICES, default='pending')
    payment_method = models.CharField(max_length=32, blank=True, default='')
    payment_reference = models.CharField(max_length=64, blank=True, default='')
    total = models.DecimalField(max_digits=12, decimal_places=2)
    # Shipping information
    shipping_name = models.CharField(max_length=200, blank=True, default='')
    shipping_address1 = models.CharField(max_length=200, blank=True, default='')
    shipping_address2 = models.CharField(max_length=200, blank=True, default='')
    shipping_city = models.CharField(max_length=120, blank=True, default='')
    shipping_state = models.CharField(max_length=120, blank=True, default='')
    shipping_postal_code = models.CharField(max_length=32, blank=True, default='')
    shipping_country = models.CharField(max_length=120, blank=True, default='')
    shipping_phone = models.CharField(max_length=32, blank=True, default='')
    shipping_method = models.CharField(max_length=120, blank=True, default='')
    tracking_number = models.CharField(max_length=120, blank=True, default='')
    shipped_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"Order {self.order_number}"


class Customer(models.Model):
    first_name = models.CharField(max_length=120, db_index=True)
    last_name = models.CharField(max_length=120, db_index=True)
    email = models.EmailField(unique=True, db_index=True)
    phone = models.CharField(max_length=32, blank=True, default='', db_index=True)
    profile_image = models.ImageField(upload_to='customers/%Y/%m/', blank=True)
    last_login = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.first_name} {self.last_name}"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self) -> str:
        return f"{self.product.name} x{self.quantity}"


# --- Settings models (singleton-ish via pk=1) ---
class StoreSettings(models.Model):
    name = models.CharField(max_length=200, default='My Store')
    logo = models.ImageField(upload_to='store/logo/', blank=True)
    email = models.EmailField(blank=True, default='')
    phone = models.CharField(max_length=32, blank=True, default='')
    address = models.CharField(max_length=255, blank=True, default='')
    city = models.CharField(max_length=100, blank=True, default='')
    country = models.CharField(max_length=100, blank=True, default='')
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return "Store Settings"


class PaymentSettings(models.Model):
    stripe_enabled = models.BooleanField(default=False)
    stripe_publishable_key = models.CharField(max_length=200, blank=True, default='')
    stripe_secret_key = models.CharField(max_length=200, blank=True, default='')
    paypal_enabled = models.BooleanField(default=False)
    paypal_client_id = models.CharField(max_length=200, blank=True, default='')
    paypal_secret = models.CharField(max_length=200, blank=True, default='')
    cod_enabled = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return "Payment Settings"


class ShippingMethod(models.Model):
    name = models.CharField(max_length=120)
    flat_rate = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['sort_order', 'name']

    def __str__(self) -> str:
        return self.name


class TaxRule(models.Model):
    name = models.CharField(max_length=120)
    country = models.CharField(max_length=100, blank=True, default='')
    state = models.CharField(max_length=100, blank=True, default='')
    rate_percent = models.DecimalField(max_digits=6, decimal_places=3, default=0)
    is_active = models.BooleanField(default=True)

    def __str__(self) -> str:
        return f"{self.name} ({self.rate_percent}%)"
                                                                                                                                                                       

class ThemeSettings(models.Model):
    primary_color = models.CharField(max_length=20, default='#3b82f6')
    accent_color = models.CharField(max_length=20, default='#22c55e')
    background_color = models.CharField(max_length=20, default='#0f1115')
    surface_color = models.CharField(max_length=20, default='#111827')
    text_color = models.CharField(max_length=20, default='#e5e7eb')
    font_family = models.CharField(max_length=120, default='Inter, system-ui, -apple-system, Segoe UI, Roboto, Ubuntu, Cantarell, Noto Sans, Helvetica Neue, Arial, "Apple Color Emoji", "Segoe UI Emoji"')
    button_radius = models.PositiveIntegerField(default=6)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return "Theme Settings"
