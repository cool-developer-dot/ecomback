from django.urls import path
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse, HttpResponseBadRequest, HttpResponse
from django.utils import timezone
from django.db.models import Sum, Count, F, Q
from django.db import models
from django.db.models.functions import TruncDay, TruncWeek, TruncMonth, TruncYear
from datetime import timedelta
from backend.models import Order, OrderItem, Product, Customer, Category, StoreSettings, PaymentSettings, ShippingMethod, TaxRule, ThemeSettings
from django.views.decorators.http import require_http_methods
from django.core.mail import send_mail
from django.conf import settings
from django.views.decorators.cache import cache_page


@staff_member_required
def dashboard(request):
    # Summary counts
    total_revenue = Order.objects.aggregate(s=Sum('total'))['s'] or 0
    orders_count = Order.objects.count()
    customers_count = Customer.objects.count()
    products_count = Product.objects.count()

    # Recent orders
    recent_orders = Order.objects.select_related().order_by('-created_at')[:10]

    context = {
        'total_revenue': total_revenue,
        'orders_count': orders_count,
        'customers_count': customers_count,
        'products_count': products_count,
        'recent_orders': recent_orders,
    }
    return render(request, 'admin/dashboard.html', context)


@staff_member_required
@cache_page(60)
def sales_timeseries_api(request):
    # Date range filter (last 30d default)
    try:
        days = int(request.GET.get('days', '30'))
    except ValueError:
        days = 30
    end = timezone.now().date()
    start = end - timedelta(days=days - 1)

    qs = (
        Order.objects.filter(created_at__date__range=(start, end))
        .extra(select={'date': "DATE(created_at)"})
        .values('date')
        .annotate(revenue=Sum('total'), orders=Count('id'))
        .order_by('date')
    )

    labels = []
    revenue = []
    orders = []
    day = start
    data_map = {str(x['date']): x for x in qs}
    while day <= end:
        key = str(day)
        labels.append(key)
        revenue.append(float(data_map.get(key, {}).get('revenue') or 0))
        orders.append(int(data_map.get(key, {}).get('orders') or 0))
        day += timedelta(days=1)

    return JsonResponse({'labels': labels, 'revenue': revenue, 'orders': orders})


@staff_member_required
@cache_page(120)
def category_share_api(request):
    qs = (
        OrderItem.objects.values('product__category__name')
        .annotate(amount=Sum(F('unit_price') * F('quantity')))
        .order_by('-amount')
    )
    labels = [x['product__category__name'] for x in qs]
    values = [float(x['amount']) if x['amount'] is not None else 0 for x in qs]
    return JsonResponse({'labels': labels, 'values': values})


urlpatterns = [
    path('', dashboard, name='admin-dashboard'),
    path('api/sales/', sales_timeseries_api, name='admin-sales-timeseries'),
    path('api/category-share/', category_share_api, name='admin-category-share'),
    # Order manager
    path('orders/', staff_member_required(lambda r: render(r, 'admin/orders/list.html')), name='admin-orders'),
    path('api/orders/', staff_member_required(lambda r: orders_api(r)), name='admin-orders-api'),
    path('api/orders/<int:order_id>/', staff_member_required(lambda r, order_id: order_detail_api(r, order_id)), name='admin-order-detail-api'),
    path('api/orders/<int:order_id>/status/', staff_member_required(lambda r, order_id: order_status_update_api(r, order_id)), name='admin-order-status-update'),
    # Customer manager
    path('customers/', staff_member_required(lambda r: render(r, 'admin/customers/list.html')), name='admin-customers'),
    path('api/customers/', staff_member_required(lambda r: customers_api(r)), name='admin-customers-api'),
    path('api/customers/export.csv', staff_member_required(lambda r: customers_export_csv(r)), name='admin-customers-export-csv'),
    path('api/customers/export.xlsx', staff_member_required(lambda r: customers_export_xlsx(r)), name='admin-customers-export-xlsx'),
    # Reports module
    path('reports/', staff_member_required(lambda r: render(r, 'admin/reports/index.html')), name='admin-reports'),
    path('api/reports/sales/', staff_member_required(lambda r: reports_sales_api(r)), name='admin-reports-sales'),
    path('api/reports/category/', staff_member_required(lambda r: reports_category_api(r)), name='admin-reports-category'),
    path('api/reports/acquisition/', staff_member_required(lambda r: reports_acquisition_api(r)), name='admin-reports-acquisition'),
    path('api/reports/products/', staff_member_required(lambda r: reports_products_api(r)), name='admin-reports-products'),
    path('api/reports/export/sales.csv', staff_member_required(lambda r: export_sales_csv(r)), name='admin-export-sales-csv'),
    path('api/reports/export/products.csv', staff_member_required(lambda r: export_products_csv(r)), name='admin-export-products-csv'),
    path('api/reports/export/category.csv', staff_member_required(lambda r: export_category_csv(r)), name='admin-export-category-csv'),
    path('api/reports/export/summary.pdf', staff_member_required(lambda r: export_summary_pdf(r)), name='admin-export-summary-pdf'),
    # Settings panel (custom UI)
    path('settings/', staff_member_required(lambda r: render(r, 'admin/settings/index.html')), name='admin-settings'),
    path('api/settings/store', staff_member_required(lambda r: api_store_settings(r)), name='admin-api-store-settings'),
    path('api/settings/payment', staff_member_required(lambda r: api_payment_settings(r)), name='admin-api-payment-settings'),
    path('api/settings/theme', staff_member_required(lambda r: api_theme_settings(r)), name='admin-api-theme-settings'),
    # Universal search
    path('search/', staff_member_required(lambda r: render(r, 'admin/search/index.html')), name='admin-search'),
    path('api/search/', staff_member_required(lambda r: search_api(r)), name='admin-search-api'),
    path('api/search/suggest/', staff_member_required(lambda r: search_suggest_api(r)), name='admin-search-suggest'),
]


# Orders API: filter by status, date range, customer query
@require_http_methods(["GET"])
@cache_page(15)
def orders_api(request):
    status_filter = request.GET.get('status')
    start_date = request.GET.get('start')
    end_date = request.GET.get('end')
    q = request.GET.get('q')

    orders = Order.objects.select_related('customer').order_by('-created_at')
    if status_filter:
        orders = orders.filter(status=status_filter)
    if start_date:
        orders = orders.filter(created_at__date__gte=start_date)
    if end_date:
        orders = orders.filter(created_at__date__lte=end_date)
    if q:
        orders = orders.filter(
            Q(order_number__icontains=q) |
            Q(customer__first_name__icontains=q) |
            Q(customer__last_name__icontains=q) |
            Q(customer__email__icontains=q)
        )

    data = [
        {
            'id': o.id,
            'order_number': o.order_number,
            'status': o.status,
            'payment_status': o.payment_status,
            'total': float(o.total),
            'created_at': o.created_at.strftime('%Y-%m-%d %H:%M'),
            'customer': {
                'name': (o.customer.__str__() if o.customer else (o.shipping_name or '')),
                'email': (o.customer.email if o.customer else ''),
            },
        }
        for o in orders[:200]
    ]
    return JsonResponse({'orders': data})


@require_http_methods(["GET"])
def order_detail_api(request, order_id: int):
    order = get_object_or_404(Order.objects.select_related('customer').prefetch_related('items__product'), pk=order_id)
    data = {
        'id': order.id,
        'order_number': order.order_number,
        'status': order.status,
        'payment_status': order.payment_status,
        'payment_method': order.payment_method,
        'payment_reference': order.payment_reference,
        'total': float(order.total),
        'created_at': order.created_at.strftime('%Y-%m-%d %H:%M'),
        'shipping': {
            'name': order.shipping_name,
            'address1': order.shipping_address1,
            'address2': order.shipping_address2,
            'city': order.shipping_city,
            'state': order.shipping_state,
            'postal_code': order.shipping_postal_code,
            'country': order.shipping_country,
            'phone': order.shipping_phone,
            'method': order.shipping_method,
            'tracking_number': order.tracking_number,
            'shipped_at': order.shipped_at.isoformat() if order.shipped_at else None,
            'delivered_at': order.delivered_at.isoformat() if order.delivered_at else None,
        },
        'customer': {
            'name': order.customer.__str__() if order.customer else '',
            'email': order.customer.email if order.customer else '',
        },
        'items': [
            {
                'id': it.id,
                'product': it.product.name,
                'quantity': it.quantity,
                'unit_price': float(it.unit_price),
                'subtotal': float(it.unit_price * it.quantity),
            } for it in order.items.all()
        ]
    }
    return JsonResponse(data)


@require_http_methods(["POST"])  # one-click status update
def order_status_update_api(request, order_id: int):
    import json
    order = get_object_or_404(Order, pk=order_id)
    try:
        payload = json.loads(request.body or '{}')
    except ValueError:
        return HttpResponseBadRequest('Invalid JSON')
    new_status = payload.get('status')
    if new_status not in {'pending', 'shipped', 'delivered', 'cancelled'}:
        return HttpResponseBadRequest('Invalid status')

    # Update timestamps for shipped/delivered
    now = timezone.now()
    if new_status == 'shipped' and not order.shipped_at:
        order.shipped_at = now
    if new_status == 'delivered' and not order.delivered_at:
        order.delivered_at = now
    order.status = new_status
    order.save(update_fields=['status', 'shipped_at', 'delivered_at', 'updated_at'])

    # Notify customer via email, if available
    recipient = None
    if order.customer and order.customer.email:
        recipient = order.customer.email
    elif order.shipping_name and (order.customer is None):
        # no email available; skip
        recipient = None
    if recipient:
        try:
            subject = f"Your order {order.order_number} is now {new_status.title()}"
            message = (
                f"Hello,\n\nYour order {order.order_number} status has changed to {new_status.title()}.\n"
                f"Tracking: {order.tracking_number or 'N/A'}\n\nThank you."
            )
            send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [recipient], fail_silently=True)
        except Exception:
            pass

    return JsonResponse({'ok': True, 'status': order.status})


@require_http_methods(["GET"])
def customers_api(request):
    q = request.GET.get('q')
    min_spend = request.GET.get('min_spend')
    max_spend = request.GET.get('max_spend')
    activity = request.GET.get('activity')  # 'active' | 'inactive'
    segment = request.GET.get('segment')  # 'top' | 'inactive'
    limit = int(request.GET.get('limit', '100'))

    customers = Customer.objects.all()
    if q:
        customers = customers.filter(
            Q(first_name__icontains=q) | Q(last_name__icontains=q) | Q(email__icontains=q) | Q(phone__icontains=q)
        )

    # Activity filters using recent orders
    now = timezone.now()
    active_cutoff = now - timedelta(days=90)
    inactive_cutoff = now - timedelta(days=180)
    if activity == 'active':
        customers = customers.filter(orders__created_at__gte=active_cutoff).distinct()
    elif activity == 'inactive':
        customers = customers.exclude(orders__created_at__gte=inactive_cutoff).distinct()

    # Spend filters via annotate
    customers = customers.annotate(
        orders_count=Count('orders', distinct=True),
        total_spend=Sum('orders__total'),
        last_order_at=models.Max('orders__created_at'),
    )
    if min_spend:
        try:
            customers = customers.filter(total_spend__gte=float(min_spend))
        except ValueError:
            pass
    if max_spend:
        try:
            customers = customers.filter(total_spend__lte=float(max_spend))
        except ValueError:
            pass

    if segment == 'top':
        customers = customers.order_by('-total_spend')
    elif segment == 'inactive':
        customers = customers.order_by('last_login')
    else:
        customers = customers.order_by('-created_at')

    customers = customers[:limit]

    # Build timeseries sparkline (last 6 months monthly spend)
    end_month = timezone.now().date().replace(day=1)
    months = []
    for i in range(6):
        m = (end_month.replace(day=1) - timedelta(days=1)).replace(day=1) if i > 0 else end_month
        if i == 0:
            months.append(end_month)
        else:
            months.append(m)
            end_month = m
    months = list(reversed(months))

    results = []
    for c in customers:
        # image url
        image_url = c.profile_image.url if getattr(c, 'profile_image', None) and c.profile_image else ''
        # compute per-month spend for last 6 months (SQLite strftime)
        start_date = months[0]
        series_map = {
            x['m']: float(x['amt']) if x['amt'] is not None else 0.0
            for x in (
                Order.objects.filter(customer=c, created_at__date__gte=start_date)
                .extra(select={'m': "strftime('%Y-%m', created_at)"})
                .values('m')
                .annotate(amt=Sum('total'))
            )
        }
        series = []
        for m in months:
            key = m.strftime('%Y-%m')
            series.append(series_map.get(key, 0.0))
        results.append({
            'id': c.id,
            'name': str(c),
            'email': c.email,
            'phone': c.phone,
            'image_url': image_url,
            'orders_count': int(c.orders_count or 0),
            'total_spend': float(c.total_spend or 0),
            'last_login': c.last_login.isoformat() if c.last_login else None,
            'series': series,
        })

    return JsonResponse({'customers': results})


@require_http_methods(["GET"])
def customers_export_csv(request):
    import csv
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename=customers.csv'
    writer = csv.writer(response)
    writer.writerow(['Name', 'Email', 'Phone', 'Orders', 'Total Spend', 'Last Login'])

    q = request.GET.get('q')
    customers = Customer.objects.all().annotate(
        orders_count=Count('orders', distinct=True),
        total_spend=Sum('orders__total'),
    )
    if q:
        customers = customers.filter(Q(first_name__icontains=q) | Q(last_name__icontains=q) | Q(email__icontains=q))
    for c in customers:
        writer.writerow([
            str(c), c.email, c.phone, int(c.orders_count or 0), float(c.total_spend or 0), c.last_login.strftime('%Y-%m-%d %H:%M') if c.last_login else ''
        ])
    return response


@require_http_methods(["GET"])
def customers_export_xlsx(request):
    try:
        from openpyxl import Workbook
    except Exception:
        return HttpResponseBadRequest('openpyxl not installed')
    wb = Workbook()
    ws = wb.active
    ws.append(['Name', 'Email', 'Phone', 'Orders', 'Total Spend', 'Last Login'])
    q = request.GET.get('q')
    customers = Customer.objects.all().annotate(
        orders_count=Count('orders', distinct=True),
        total_spend=Sum('orders__total'),
    )
    if q:
        customers = customers.filter(Q(first_name__icontains=q) | Q(last_name__icontains=q) | Q(email__icontains=q))
    for c in customers:
        ws.append([str(c), c.email, c.phone, int(c.orders_count or 0), float(c.total_spend or 0), c.last_login.strftime('%Y-%m-%d %H:%M') if c.last_login else ''])
    from django.http import HttpResponse
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename=customers.xlsx'
    wb.save(response)
    return response


# Reports: Sales trends
@require_http_methods(["GET"])
@cache_page(60)
def reports_sales_api(request):
    gran = request.GET.get('granularity', 'day')  # day|week|month|year
    try:
        start = request.GET.get('start')
        end = request.GET.get('end')
        if start:
            start_date = timezone.datetime.fromisoformat(start).date()
        else:
            start_date = (timezone.now() - timedelta(days=29)).date()
        if end:
            end_date = timezone.datetime.fromisoformat(end).date()
        else:
            end_date = timezone.now().date()
    except Exception:
        return HttpResponseBadRequest('Invalid date')

    trunc = {'day': TruncDay, 'week': TruncWeek, 'month': TruncMonth, 'year': TruncYear}.get(gran, TruncDay)
    qs = (
        Order.objects.filter(created_at__date__range=(start_date, end_date))
        .annotate(bucket=trunc('created_at'))
        .values('bucket')
        .annotate(revenue=Sum('total'), orders=Count('id'))
        .order_by('bucket')
    )
    labels = []
    revenue = []
    orders = []
    for row in qs:
        b = row['bucket']
        if isinstance(b, timezone.datetime):
            b = b.date()
        # format label
        if gran == 'day':
            label = b.strftime('%Y-%m-%d')
        elif gran == 'week':
            iso = b.isocalendar()
            label = f"{iso[0]}-{iso[1]:02d}"
        elif gran == 'month':
            label = b.strftime('%Y-%m')
        else:
            label = b.strftime('%Y')
        labels.append(label)
        revenue.append(float(row['revenue'] or 0))
        orders.append(int(row['orders'] or 0))
    return JsonResponse({'labels': labels, 'revenue': revenue, 'orders': orders})


# Reports: Category comparison
@require_http_methods(["GET"])
@cache_page(120)
def reports_category_api(request):
    start = request.GET.get('start')
    end = request.GET.get('end')
    try:
        start_date = timezone.datetime.fromisoformat(start).date() if start else (timezone.now() - timedelta(days=29)).date()
        end_date = timezone.datetime.fromisoformat(end).date() if end else timezone.now().date()
    except Exception:
        return HttpResponseBadRequest('Invalid date')
    qs = (
        OrderItem.objects.filter(order__created_at__date__range=(start_date, end_date))
        .values('product__category__name')
        .annotate(amount=Sum(F('unit_price') * F('quantity')))
        .order_by('-amount')
    )
    labels = [x['product__category__name'] or 'Uncategorized' for x in qs]
    values = [float(x['amount'] or 0) for x in qs]
    return JsonResponse({'labels': labels, 'values': values})


# Reports: Acquisition & retention
@require_http_methods(["GET"])
@cache_page(120)
def reports_acquisition_api(request):
    try:
        start = request.GET.get('start')
        end = request.GET.get('end')
        start_date = timezone.datetime.fromisoformat(start).date() if start else (timezone.now() - timedelta(days=29)).date()
        end_date = timezone.datetime.fromisoformat(end).date() if end else timezone.now().date()
    except Exception:
        return HttpResponseBadRequest('Invalid date')

    # customers with orders in period
    customers_in_period = Customer.objects.filter(orders__created_at__date__range=(start_date, end_date)).distinct()

    # earliest order per customer
    cust_qs = customers_in_period.annotate(first_order=models.Min('orders__created_at'))
    new_customers = cust_qs.filter(first_order__date__gte=start_date, first_order__date__lte=end_date).count()
    returning_customers = cust_qs.filter(first_order__date__lt=start_date).count()
    total_customers = customers_in_period.count()
    repeat_rate = (returning_customers / total_customers) if total_customers else 0.0

    # new customers timeseries by month
    month_qs = (
        Customer.objects.annotate(first_order=models.Min('orders__created_at'))
        .filter(first_order__date__range=(start_date, end_date))
        .annotate(bucket=TruncMonth('first_order'))
        .values('bucket')
        .annotate(count=Count('id'))
        .order_by('bucket')
    )
    data_map = {(x['bucket'].date() if isinstance(x['bucket'], timezone.datetime) else x['bucket']).strftime('%Y-%m'): x['count'] for x in month_qs}
    labels = []
    values = []
    # month buckets from start to end
    cur = timezone.datetime.combine(start_date.replace(day=1), timezone.datetime.min.time())
    end_m = timezone.datetime.combine(end_date.replace(day=1), timezone.datetime.min.time())
    while cur <= end_m:
        key = cur.strftime('%Y-%m')
        labels.append(key)
        values.append(int(data_map.get(key, 0)))
        year = cur.year + (1 if cur.month == 12 else 0)
        month = 1 if cur.month == 12 else cur.month + 1
        cur = cur.replace(year=year, month=month, day=1)

    return JsonResponse({
        'summary': {
            'new_customers': new_customers,
            'returning_customers': returning_customers,
            'total_customers': total_customers,
            'repeat_rate': repeat_rate,
        },
        'series': { 'labels': labels, 'values': values }
    })


# Reports: products ranking (top and slow movers)
@require_http_methods(["GET"])
@cache_page(60)
def reports_products_api(request):
    try:
        start = request.GET.get('start')
        end = request.GET.get('end')
        start_date = timezone.datetime.fromisoformat(start).date() if start else (timezone.now() - timedelta(days=29)).date()
        end_date = timezone.datetime.fromisoformat(end).date() if end else timezone.now().date()
    except Exception:
        return HttpResponseBadRequest('Invalid date')
    limit = int(request.GET.get('limit', '10'))
    qs = (
        OrderItem.objects.filter(order__created_at__date__range=(start_date, end_date))
        .values('product__id', 'product__name', 'product__sku')
        .annotate(qty=Sum('quantity'), amount=Sum(F('unit_price') * F('quantity')))
    )
    top = sorted(qs, key=lambda x: (x['qty'] or 0), reverse=True)[:limit]
    slow = sorted(qs, key=lambda x: (x['qty'] or 0))[:limit]
    # serialize
    def ser(rows):
        return [
            {
                'id': r['product__id'],
                'name': r['product__name'],
                'sku': r['product__sku'],
                'qty': int(r['qty'] or 0),
                'amount': float(r['amount'] or 0),
            } for r in rows
        ]
    return JsonResponse({'top': ser(top), 'slow': ser(slow)})


# Exports
@require_http_methods(["GET"])
def export_sales_csv(request):
    import json
    res = reports_sales_api(request)
    data = json.loads(res.content.decode('utf-8'))
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename=sales_trends.csv'
    import csv
    w = csv.writer(response)
    w.writerow(['bucket', 'orders', 'revenue'])
    for i, label in enumerate(data['labels']):
        w.writerow([label, data['orders'][i], data['revenue'][i]])
    return response


@require_http_methods(["GET"])
def export_products_csv(request):
    import json
    res = reports_products_api(request)
    data = json.loads(res.content.decode('utf-8'))
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename=products_ranking.csv'
    import csv
    w = csv.writer(response)
    w.writerow(['type', 'product_id', 'name', 'sku', 'qty', 'amount'])
    for row in data['top']:
        w.writerow(['top', row['id'], row['name'], row['sku'], row['qty'], row['amount']])
    for row in data['slow']:
        w.writerow(['slow', row['id'], row['name'], row['sku'], row['qty'], row['amount']])
    return response


@require_http_methods(["GET"])
def export_category_csv(request):
    import json
    res = reports_category_api(request)
    data = json.loads(res.content.decode('utf-8'))
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename=category_sales.csv'
    import csv
    w = csv.writer(response)
    w.writerow(['category', 'amount'])
    for i, label in enumerate(data['labels']):
        w.writerow([label, data['values'][i]])
    return response


@require_http_methods(["GET"])
def export_summary_pdf(request):
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.pdfgen import canvas
    except Exception:
        return HttpResponseBadRequest('reportlab not installed')
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename=report_summary.pdf'
    c = canvas.Canvas(response, pagesize=letter)
    width, height = letter
    c.setFont("Helvetica-Bold", 16)
    c.drawString(40, height - 40, "Sales Report Summary")
    # Include a few summary metrics
    # Total revenue and orders in last 30 days
    end = timezone.now().date()
    start = end - timedelta(days=29)
    agg = Order.objects.filter(created_at__date__range=(start, end)).aggregate(rev=Sum('total'), cnt=Count('id'))
    c.setFont("Helvetica", 12)
    c.drawString(40, height - 70, f"Period: {start} to {end}")
    c.drawString(40, height - 90, f"Total Revenue: ${float(agg['rev'] or 0):,.2f}")
    c.drawString(40, height - 110, f"Total Orders: {int(agg['cnt'] or 0)}")
    # Top 5 products
    qs = (
        OrderItem.objects.filter(order__created_at__date__range=(start, end))
        .values('product__name')
        .annotate(qty=Sum('quantity'), amt=Sum(F('unit_price') * F('quantity')))
        .order_by('-qty')[:5]
    )
    c.setFont("Helvetica-Bold", 12)
    c.drawString(40, height - 140, "Top Products (Qty)")
    y = height - 160
    c.setFont("Helvetica", 11)
    for r in qs:
        c.drawString(50, y, f"{r['product__name']}  —  {int(r['qty'] or 0)} units  —  ${float(r['amt'] or 0):,.2f}")
        y -= 16
        if y < 60:
            c.showPage()
            y = height - 60
    c.showPage()
    c.save()
    return response


# --- Settings APIs (simple upsert for singleton models) ---
@require_http_methods(["GET", "POST"])
def api_store_settings(request):
    obj, _ = StoreSettings.objects.get_or_create(pk=1)
    if request.method == 'POST':
        obj.name = request.POST.get('name', obj.name)
        obj.email = request.POST.get('email', obj.email)
        obj.phone = request.POST.get('phone', obj.phone)
        obj.address = request.POST.get('address', obj.address)
        obj.city = request.POST.get('city', obj.city)
        obj.country = request.POST.get('country', obj.country)
        if 'logo' in request.FILES:
            obj.logo = request.FILES['logo']
        obj.save()
        return redirect('admin:dashboard:admin-settings')
    return JsonResponse({
        'name': obj.name,
        'email': obj.email,
        'phone': obj.phone,
        'address': obj.address,
        'city': obj.city,
        'country': obj.country,
        'logo_url': obj.logo.url if obj.logo else ''
    })


@require_http_methods(["GET", "POST"])
def api_payment_settings(request):
    obj, _ = PaymentSettings.objects.get_or_create(pk=1)
    if request.method == 'POST':
        obj.stripe_enabled = request.POST.get('stripe_enabled') == 'on'
        obj.stripe_publishable_key = request.POST.get('stripe_publishable_key', obj.stripe_publishable_key)
        obj.stripe_secret_key = request.POST.get('stripe_secret_key', obj.stripe_secret_key)
        obj.paypal_enabled = request.POST.get('paypal_enabled') == 'on'
        obj.paypal_client_id = request.POST.get('paypal_client_id', obj.paypal_client_id)
        obj.paypal_secret = request.POST.get('paypal_secret', obj.paypal_secret)
        obj.cod_enabled = request.POST.get('cod_enabled') == 'on'
        obj.save()
        return redirect('admin:dashboard:admin-settings')
    return JsonResponse({
        'stripe_enabled': obj.stripe_enabled,
        'stripe_publishable_key': obj.stripe_publishable_key,
        'paypal_enabled': obj.paypal_enabled,
        'paypal_client_id': obj.paypal_client_id,
        'cod_enabled': obj.cod_enabled,
    })


@require_http_methods(["GET", "POST"])
def api_theme_settings(request):
    obj, _ = ThemeSettings.objects.get_or_create(pk=1)
    if request.method == 'POST':
        obj.primary_color = request.POST.get('primary_color', obj.primary_color)
        obj.accent_color = request.POST.get('accent_color', obj.accent_color)
        obj.background_color = request.POST.get('background_color', obj.background_color)
        obj.surface_color = request.POST.get('surface_color', obj.surface_color)
        obj.text_color = request.POST.get('text_color', obj.text_color)
        obj.font_family = request.POST.get('font_family', obj.font_family)
        try:
            obj.button_radius = int(request.POST.get('button_radius', obj.button_radius))
        except Exception:
            pass
        obj.save()
        return redirect('admin:dashboard:admin-settings')
    return JsonResponse({
        'primary_color': obj.primary_color,
        'accent_color': obj.accent_color,
        'background_color': obj.background_color,
        'surface_color': obj.surface_color,
        'text_color': obj.text_color,
        'font_family': obj.font_family,
        'button_radius': obj.button_radius,
    })


# --- Universal Search APIs ---
@require_http_methods(["GET"])
@cache_page(15)
def search_suggest_api(request):
    q = (request.GET.get('q') or '').strip()
    limit = int(request.GET.get('limit', '8'))
    results = []
    if not q:
        return JsonResponse({'items': []})

    # Products
    products = (
        Product.objects.select_related('category')
        .filter(Q(name__icontains=q) | Q(sku__icontains=q) | Q(slug__icontains=q))
        .order_by('name')[:limit]
    )
    for p in products:
        icon = p.category.image.url if (getattr(p.category, 'image', None) and p.category.image) else ''
        results.append({
            'type': 'product', 'title': p.name, 'subtitle': f"SKU {p.sku}", 'icon': icon,
            'url': f"/admin/backend/product/{p.id}/change/"
        })
        if len(results) >= limit:
            return JsonResponse({'items': results})

    # Orders
    orders = (
        Order.objects.select_related('customer')
        .filter(Q(order_number__icontains=q) | Q(customer__first_name__icontains=q) | Q(customer__last_name__icontains=q) | Q(customer__email__icontains=q))
        .order_by('-created_at')[:limit]
    )
    for o in orders:
        results.append({
            'type': 'order', 'title': f"Order {o.order_number}", 'subtitle': f"{o.status.title()} · ${float(o.total):.2f}", 'icon': '',
            'url': f"/admin/backend/order/{o.id}/change/"
        })
        if len(results) >= limit:
            return JsonResponse({'items': results})

    # Customers
    customers = (
        Customer.objects.filter(Q(first_name__icontains=q) | Q(last_name__icontains=q) | Q(email__icontains=q))
        .order_by('first_name')[:limit]
    )
    for c in customers:
        results.append({
            'type': 'customer', 'title': str(c), 'subtitle': c.email, 'icon': '',
            'url': f"/admin/backend/customer/{c.id}/change/"
        })
        if len(results) >= limit:
            break

    return JsonResponse({'items': results})


@require_http_methods(["GET"])
@cache_page(30)
def search_api(request):
    q = (request.GET.get('q') or '').strip()
    item_type = request.GET.get('type')  # product|order|customer|all
    price_min = request.GET.get('price_min')
    price_max = request.GET.get('price_max')
    date_start = request.GET.get('start')
    date_end = request.GET.get('end')
    status = request.GET.get('status')

    data = {'products': [], 'orders': [], 'customers': []}

    if item_type in (None, '', 'all', 'product'):
        prod_qs = Product.objects.select_related('category').all()
        if q:
            prod_qs = prod_qs.filter(Q(name__icontains=q) | Q(sku__icontains=q) | Q(slug__icontains=q))
        if price_min:
            try: prod_qs = prod_qs.filter(price__gte=float(price_min))
            except Exception: pass
        if price_max:
            try: prod_qs = prod_qs.filter(price__lte=float(price_max))
            except Exception: pass
        data['products'] = [
            {
                'id': p.id, 'name': p.name, 'sku': p.sku, 'price': float(p.price),
                'category': p.category.name if p.category else '',
                'category_icon': (p.category.image.url if (getattr(p.category, 'image', None) and p.category.image) else ''),
                'url': f"/admin/backend/product/{p.id}/change/",
            }
            for p in prod_qs.order_by('-id')[:100]
        ]

    if item_type in (None, '', 'all', 'order'):
        ord_qs = Order.objects.select_related('customer').all()
        if q:
            ord_qs = ord_qs.filter(Q(order_number__icontains=q) | Q(customer__first_name__icontains=q) | Q(customer__last_name__icontains=q) | Q(customer__email__icontains=q))
        if status:
            ord_qs = ord_qs.filter(status=status)
        if date_start:
            ord_qs = ord_qs.filter(created_at__date__gte=date_start)
        if date_end:
            ord_qs = ord_qs.filter(created_at__date__lte=date_end)
        data['orders'] = [
            {
                'id': o.id, 'order_number': o.order_number, 'status': o.status,
                'total': float(o.total), 'created_at': o.created_at.strftime('%Y-%m-%d %H:%M'),
                'customer': (str(o.customer) if o.customer else ''),
                'url': f"/admin/backend/order/{o.id}/change/",
            }
            for o in ord_qs.order_by('-created_at')[:100]
        ]

    if item_type in (None, '', 'all', 'customer'):
        cus_qs = Customer.objects.all()
        if q:
            cus_qs = cus_qs.filter(Q(first_name__icontains=q) | Q(last_name__icontains=q) | Q(email__icontains=q) | Q(phone__icontains=q))
        if date_start:
            cus_qs = cus_qs.filter(created_at__date__gte=date_start)
        if date_end:
            cus_qs = cus_qs.filter(created_at__date__lte=date_end)
        data['customers'] = [
            {
                'id': c.id, 'name': str(c), 'email': c.email, 'phone': c.phone,
                'url': f"/admin/backend/customer/{c.id}/change/",
            }
            for c in cus_qs.order_by('-created_at')[:100]
        ]

    return JsonResponse(data)

