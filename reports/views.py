import csv
import tempfile
from collections import Counter
from uuid import uuid4

from django.contrib.auth.decorators import user_passes_test
from django.http import HttpResponse
from django.shortcuts import render
from django.urls import reverse_lazy

from inventory.models import Ingredient
from . import charts

manager_required = user_passes_test(
    lambda user: user.is_active and user.is_superuser, login_url=reverse_lazy('login')
)


@manager_required
def dashboard(request):
    totals, hours, rows, integrated = charts.report_data()
    charts.generate_charts(totals, hours)
    categories, matrix, peak, average = charts.hour_category_matrix(rows)
    counts = Counter(hours)
    peak_orders = min(counts, key=lambda h: (-counts[h], h)) if counts else None
    low_stock = [ingredient for ingredient in Ingredient.objects.all() if ingredient.is_low()]
    return render(request, 'reports/dashboard.html', {
        'integrated': integrated, 'has_orders': bool(hours), 'order_count': len(hours),
        'portions': sum(totals.values()), 'low_stock': low_stock,
        'peak_hour': f'{peak_orders:02d}:00' if peak_orders is not None else '—',
        'portion_peak': f'{peak:02d}:00' if peak is not None else '—',
        'average': average, 'category_count': len(categories),
        'cache_version': uuid4().hex,
    })


def _safe_cell(value):
    # Food names are user-entered; prevent spreadsheet formula interpretation.
    return "'" + value if value.startswith(('=', '+', '-', '@', '\t', '\r', '\n')) else value


@manager_required
def export_csv(request):
    totals, hours, _, _ = charts.report_data()
    # The syllabus demonstrates file writing; with closes the file automatically.
    with tempfile.TemporaryFile(mode='w+', encoding='utf-8', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['Food item', 'Portions ordered'])
        for name, qty in sorted(totals.items(), key=lambda pair: (-pair[1], pair[0])):
            writer.writerow([_safe_cell(name), qty])
        writer.writerow([])
        writer.writerow(['Hour of day', 'Orders'])
        counts = Counter(hours)
        for hour in range(24):
            writer.writerow([f'{hour:02d}:00', counts[hour]])
        file.seek(0)
        response = HttpResponse(file.read(), content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="campus-bite-summary.csv"'
    return response
