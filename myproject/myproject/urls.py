"""
URL configuration for myproject project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.urls import path, re_path
from django.conf import settings
from django.conf.urls.static import static
from backend.admin_site import custom_admin_site
from django.http import HttpResponse, JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import render
from backend import views

@never_cache
def health_check(request):
    """Health check endpoint for load balancers and monitoring."""
    return HttpResponse("OK", content_type="text/plain")

def home(request):
    """Home page for the e-commerce backend."""
    return JsonResponse({
        "message": "E-commerce Backend API",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "admin": "/admin/",
            "health": "/health/",
            "api": "/api/"
        }
    })

def api_root(request):
    """API root endpoint."""
    return JsonResponse({
        "message": "E-commerce API",
        "available_endpoints": {
            "products": "/api/products/",
            "categories": "/api/categories/",
            "orders": "/api/orders/",
            "customers": "/api/customers/"
        }
    })

urlpatterns = [
    path('', home, name='home'),
    path('admin/', custom_admin_site.urls),
    path('health/', health_check, name='health_check'),
    path('api/', api_root, name='api_root'),
    
    # API endpoints
    path('api/products/', views.product_list, name='product_list'),
    path('api/products/<int:product_id>/', views.product_detail, name='product_detail'),
    path('api/categories/', views.category_list, name='category_list'),
    path('api/categories/<int:category_id>/', views.category_detail, name='category_detail'),
    path('api/orders/', views.order_list, name='order_list'),
    path('api/orders/<int:order_id>/', views.order_detail, name='order_detail'),
    path('api/customers/', views.customer_list, name='customer_list'),
    path('api/customers/<int:customer_id>/', views.customer_detail, name='customer_detail'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
