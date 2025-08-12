from django.contrib import admin
from .models import Category, Product, Order, Customer, OrderItem, ProductImage, StoreSettings, PaymentSettings, ShippingMethod, TaxRule, ThemeSettings
from django import forms
from django.utils.safestring import mark_safe
from django.db.models import Sum
from django.http import JsonResponse
from .admin_site import custom_admin_site
from django.urls import path
from django.http import HttpResponse
import csv
try:
    import openpyxl
    HAS_XLSX = True
except Exception:
    HAS_XLSX = False


@admin.register(Category, site=custom_admin_site)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('indented_name', 'parent', 'sales_bar', 'is_active', 'updated_at')
    list_filter = ('is_active', 'parent')
    search_fields = ('name', 'slug')
    prepopulated_fields = {"slug": ("name",)}
    fields = ('name', 'slug', 'parent', 'description', 'image', 'sort_order', 'is_active')
    list_per_page = 50

    class Media:
        css = {'all': ('admin/category.css',)}
        js = ('admin/category.js',)

    def indented_name(self, obj):
        level = 0
        p = obj.parent
        while p:
            level += 1
            p = p.parent
        return mark_safe('&nbsp;' * (level * 4) + obj.name)
    indented_name.short_description = 'Category'

    def sales_bar(self, obj):
        from .models import OrderItem
        total = OrderItem.objects.filter(product__category=obj).aggregate(s=Sum('quantity')).get('s') or 0
        width = min(100, int(total))
        return mark_safe(f'<div class="sales-bar"><span style="width:{width}%"></span></div> <small>{total}</small>')
    sales_bar.short_description = 'Sales'

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path('reorder/', self.admin_site.admin_view(self.reorder_view), name='backend_category_reorder'),
        ]
        return custom + urls

    def changelist_view(self, request, extra_context=None):
        if extra_context is None:
            extra_context = {}
        extra_context['has_drag_help'] = True
        return super().changelist_view(request, extra_context)

    def reorder_view(self, request):
        import json
        if request.method != 'POST':
            return JsonResponse({'ok': False}, status=405)
        data = json.loads(request.body or '{}')
        new_order = data.get('order') or []
        for idx, pk in enumerate(new_order):
            try:
                Category.objects.filter(pk=pk).update(sort_order=idx)
            except Exception:
                continue
        return JsonResponse({'ok': True})


@admin.register(Product, site=custom_admin_site)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'sku', 'category', 'price', 'stock', 'is_active', 'views', 'sales_count')
    list_filter = ('is_active', 'category')
    search_fields = ('name', 'sku', 'slug')
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ('views',)
    fieldsets = (
        (None, {'fields': ('name', 'slug', 'category', 'price', 'stock', 'sku', 'is_active')}),
        ('Details', {'fields': ('description', 'views')}),
    )

    class Media:
        css = {
            'all': ('admin/product.css',)
        }
        js = ('admin/product.js',)

    actions = ['export_csv', 'export_xlsx']

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path('import/csv/', self.admin_site.admin_view(self.import_csv_view), name='backend_product_import_csv'),
        ]
        return custom + urls

    def changelist_view(self, request, extra_context=None):
        if extra_context is None:
            extra_context = {}
        extra_context['import_csv_url'] = 'import/csv/'
        return super().changelist_view(request, extra_context)

    def export_csv(self, request, queryset):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename=products.csv'
        writer = csv.writer(response)
        writer.writerow(['name','slug','category','sku','price','stock','description','is_active'])
        for p in queryset:
            writer.writerow([p.name, p.slug, p.category.name if p.category else '', p.sku, p.price, p.stock, p.description, p.is_active])
        return response
    export_csv.short_description = 'Export selected to CSV'

    def export_xlsx(self, request, queryset):
        if not HAS_XLSX:
            self.message_user(request, 'openpyxl not installed; cannot export XLSX', level='error')
            return
        from openpyxl import Workbook
        wb = Workbook()
        ws = wb.active
        ws.append(['name','slug','category','sku','price','stock','description','is_active'])
        for p in queryset:
            ws.append([p.name, p.slug, p.category.name if p.category else '', p.sku, float(p.price), p.stock, p.description, p.is_active])
        response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response['Content-Disposition'] = 'attachment; filename=products.xlsx'
        wb.save(response)
        return response
    export_xlsx.short_description = 'Export selected to XLSX'

    def import_csv_view(self, request):
        if request.method == 'POST' and request.FILES.get('file'):
            file = request.FILES['file']
            import io
            decoded = io.TextIOWrapper(file, encoding='utf-8')
            reader = csv.DictReader(decoded)
            from .models import Category
            created = 0
            for row in reader:
                category_name = row.get('category') or ''
                category = None
                if category_name:
                    category, _ = Category.objects.get_or_create(name=category_name, defaults={'slug': category_name.lower().replace(' ','-')})
                Product.objects.update_or_create(
                    sku=row.get('sku'),
                    defaults={
                        'name': row.get('name'),
                        'slug': row.get('slug') or (row.get('name') or '').lower().replace(' ','-'),
                        'category': category,
                        'price': row.get('price') or 0,
                        'stock': row.get('stock') or 0,
                        'description': row.get('description') or '',
                        'is_active': (row.get('is_active') in ['1','true','True','yes','YES'])
                    }
                )
                created += 1
            self.message_user(request, f'Imported {created} rows')
        return HttpResponse('<form method="post" enctype="multipart/form-data">'+
                            f'{request.csrf_processing_done or ""}' +
                            '<input type="file" name="file" accept=".csv" />'+
                            '<button type="submit">Upload CSV</button></form>')


@admin.register(Order, site=custom_admin_site)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('order_number', 'status', 'total', 'created_at')
    list_filter = ('status',)
    search_fields = ('order_number',)
    inlines = []


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


OrderAdmin.inlines = [OrderItemInline]


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 0
    fields = ('image', 'sort_order', 'preview')
    readonly_fields = ('preview',)

    def preview(self, obj):
        if obj and obj.image:
            return f'<img src="{obj.image.url}" style="height:60px;border-radius:4px;" />'
        return ''
    preview.allow_tags = True
    preview.short_description = 'Preview'


ProductAdmin.inlines = [ProductImageInline]

def sales_count(self, obj):
    from django.db.models import Sum
    return obj.orderitem_set.aggregate(total=Sum('quantity')).get('total') or 0
sales_count.short_description = 'Sales'
ProductAdmin.sales_count = sales_count


@admin.register(Customer, site=custom_admin_site)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('first_name', 'last_name', 'email', 'created_at')
    search_fields = ('first_name', 'last_name', 'email')


@admin.register(ShippingMethod, site=custom_admin_site)
class ShippingMethodAdmin(admin.ModelAdmin):
    list_display = ('name', 'flat_rate', 'is_active', 'sort_order')
    list_editable = ('flat_rate', 'is_active', 'sort_order')
    search_fields = ('name',)


@admin.register(TaxRule, site=custom_admin_site)
class TaxRuleAdmin(admin.ModelAdmin):
    list_display = ('name', 'country', 'state', 'rate_percent', 'is_active')
    list_editable = ('rate_percent', 'is_active')
    search_fields = ('name', 'country', 'state')


@admin.register(StoreSettings, site=custom_admin_site)
class StoreSettingsAdmin(admin.ModelAdmin):
    fieldsets = (
        (None, {'fields': ('name', 'logo')}),
        ('Contact', {'fields': ('email', 'phone', 'address', 'city', 'country')}),
    )


@admin.register(PaymentSettings, site=custom_admin_site)
class PaymentSettingsAdmin(admin.ModelAdmin):
    fieldsets = (
        ('Stripe', {'fields': ('stripe_enabled', 'stripe_publishable_key', 'stripe_secret_key')}),
        ('PayPal', {'fields': ('paypal_enabled', 'paypal_client_id', 'paypal_secret')}),
        ('Cash On Delivery', {'fields': ('cod_enabled',)}),
    )


@admin.register(ThemeSettings, site=custom_admin_site)
class ThemeSettingsAdmin(admin.ModelAdmin):
    fieldsets = (
        ('Colors', {'fields': ('primary_color', 'accent_color', 'background_color', 'surface_color', 'text_color')}),
        ('Typography', {'fields': ('font_family',)}),
        ('Buttons', {'fields': ('button_radius',)}),
    )



