from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.serializers import serialize
from django.shortcuts import get_object_or_404
import json
from .models import Product, Category, Order, Customer, OrderItem

@csrf_exempt
@require_http_methods(["GET"])
def product_list(request):
    """Get all products."""
    products = Product.objects.filter(is_active=True)
    data = []
    for product in products:
        data.append({
            'id': product.id,
            'name': product.name,
            'slug': product.slug,
            'sku': product.sku,
            'price': str(product.price),
            'stock': product.stock,
            'description': product.description,
            'category': product.category.name,
            'views': product.views,
            'created_at': product.created_at.isoformat(),
        })
    return JsonResponse({'products': data})

@csrf_exempt
@require_http_methods(["GET"])
def product_detail(request, product_id):
    """Get a specific product."""
    product = get_object_or_404(Product, id=product_id, is_active=True)
    data = {
        'id': product.id,
        'name': product.name,
        'slug': product.slug,
        'sku': product.sku,
        'price': str(product.price),
        'stock': product.stock,
        'description': product.description,
        'category': product.category.name,
        'views': product.views,
        'created_at': product.created_at.isoformat(),
        'images': [{'id': img.id, 'image': img.image.url} for img in product.images.all()]
    }
    return JsonResponse(data)

@csrf_exempt
@require_http_methods(["GET"])
def category_list(request):
    """Get all categories."""
    categories = Category.objects.filter(is_active=True)
    data = []
    for category in categories:
        data.append({
            'id': category.id,
            'name': category.name,
            'slug': category.slug,
            'description': category.description,
            'parent': category.parent.name if category.parent else None,
            'product_count': category.products.count(),
            'created_at': category.created_at.isoformat(),
        })
    return JsonResponse({'categories': data})

@csrf_exempt
@require_http_methods(["GET"])
def category_detail(request, category_id):
    """Get a specific category with its products."""
    category = get_object_or_404(Category, id=category_id, is_active=True)
    products = category.products.filter(is_active=True)
    
    data = {
        'id': category.id,
        'name': category.name,
        'slug': category.slug,
        'description': category.description,
        'parent': category.parent.name if category.parent else None,
        'created_at': category.created_at.isoformat(),
        'products': [{
            'id': product.id,
            'name': product.name,
            'price': str(product.price),
            'stock': product.stock,
        } for product in products]
    }
    return JsonResponse(data)

@csrf_exempt
@require_http_methods(["GET"])
def order_list(request):
    """Get all orders (admin only)."""
    orders = Order.objects.all().order_by('-created_at')
    data = []
    for order in orders:
        data.append({
            'id': order.id,
            'order_number': order.order_number,
            'customer': f"{order.customer.first_name} {order.customer.last_name}" if order.customer else "Guest",
            'status': order.status,
            'payment_status': order.payment_status,
            'total': str(order.total),
            'created_at': order.created_at.isoformat(),
        })
    return JsonResponse({'orders': data})

@csrf_exempt
@require_http_methods(["GET"])
def order_detail(request, order_id):
    """Get a specific order."""
    order = get_object_or_404(Order, id=order_id)
    data = {
        'id': order.id,
        'order_number': order.order_number,
        'customer': {
            'name': f"{order.customer.first_name} {order.customer.last_name}" if order.customer else "Guest",
            'email': order.customer.email if order.customer else None,
        },
        'status': order.status,
        'payment_status': order.payment_status,
        'total': str(order.total),
        'shipping_address': {
            'name': order.shipping_name,
            'address1': order.shipping_address1,
            'address2': order.shipping_address2,
            'city': order.shipping_city,
            'state': order.shipping_state,
            'postal_code': order.shipping_postal_code,
            'country': order.shipping_country,
        },
        'items': [{
            'product_name': item.product.name,
            'quantity': item.quantity,
            'price': str(item.price),
            'total': str(item.total),
        } for item in order.items.all()],
        'created_at': order.created_at.isoformat(),
    }
    return JsonResponse(data)

@csrf_exempt
@require_http_methods(["GET"])
def customer_list(request):
    """Get all customers (admin only)."""
    customers = Customer.objects.all().order_by('-created_at')
    data = []
    for customer in customers:
        data.append({
            'id': customer.id,
            'first_name': customer.first_name,
            'last_name': customer.last_name,
            'email': customer.email,
            'phone': customer.phone,
            'order_count': customer.orders.count(),
            'created_at': customer.created_at.isoformat(),
        })
    return JsonResponse({'customers': data})

@csrf_exempt
@require_http_methods(["GET"])
def customer_detail(request, customer_id):
    """Get a specific customer."""
    customer = get_object_or_404(Customer, id=customer_id)
    data = {
        'id': customer.id,
        'first_name': customer.first_name,
        'last_name': customer.last_name,
        'email': customer.email,
        'phone': customer.phone,
        'created_at': customer.created_at.isoformat(),
        'orders': [{
            'id': order.id,
            'order_number': order.order_number,
            'status': order.status,
            'total': str(order.total),
            'created_at': order.created_at.isoformat(),
        } for order in customer.orders.all()]
    }
    return JsonResponse(data)
