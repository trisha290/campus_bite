"""Two Seaborn charts and a NumPy hour/category analysis.

Only this app owns report generation. Member 2 owns Order and OrderItem.
"""
from pathlib import Path
from threading import Lock
from uuid import uuid4

import matplotlib
matplotlib.use('Agg')  # No graphical window on a Django server.
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns

from django.apps import apps
from django.conf import settings
from django.utils import timezone

CHART_DIR = Path(settings.BASE_DIR) / 'static' / 'reports'
CHART_LOCK = Lock()
DARK, GREEN, BLUE = '#25394a', '#168477', '#536dba'


def report_data():
    """Read actual M2 models only when available; safely support the M1 branch."""
    try:
        Order = apps.get_model('orders', 'Order')
        OrderItem = apps.get_model('orders', 'OrderItem')
    except LookupError:
        return {}, [], [], False

    orders = Order.objects.exclude(status__iexact='cancelled')
    hours = [timezone.localtime(order.created_at).hour for order in orders]
    totals, category_rows = {}, []
    lines = OrderItem.objects.exclude(order__status__iexact='cancelled').select_related(
        'food__category', 'order'
    )
    for line in lines:
        name = line.food.name
        totals[name] = totals.get(name, 0) + line.quantity
        hour = timezone.localtime(line.order.created_at).hour
        category_rows.append((hour, line.food.category.name, line.quantity))
    return totals, hours, category_rows, True


def hour_category_matrix(rows):
    """Return categories, a 24 x category ndarray, peak hour and average portions/hour."""
    categories = sorted({category for _, category, _ in rows})
    matrix = np.zeros((24, len(categories)), dtype=int)
    column = {category: index for index, category in enumerate(categories)}
    for hour, category, quantity in rows:
        matrix[hour, column[category]] += quantity
    hourly_totals = matrix.sum(axis=1)
    peak = int(np.argmax(hourly_totals)) if hourly_totals.any() else None
    return categories, matrix, peak, float(hourly_totals.mean())


def _save(fig, filename, chart_dir):
    chart_dir = Path(chart_dir)
    chart_dir.mkdir(parents=True, exist_ok=True)
    target = chart_dir / filename
    # Replace completed PNG atomically so readers never see a half-written file.
    temporary = chart_dir / f'.{uuid4().hex}.png'
    try:
        fig.tight_layout(pad=2)
        fig.savefig(temporary, dpi=145, bbox_inches='tight', facecolor='white')
        temporary.replace(target)
    finally:
        plt.close(fig)
        temporary.unlink(missing_ok=True)
    return filename


def _empty(ax, text):
    ax.set_axis_off()
    ax.text(.5, .5, text, ha='center', va='center', color='#687986', fontsize=13,
            transform=ax.transAxes)


def top_items_chart(totals, chart_dir=CHART_DIR):
    ranked = sorted(totals.items(), key=lambda pair: (-pair[1], pair[0]))[:5]
    with CHART_LOCK, sns.axes_style('whitegrid'):
        fig, ax = plt.subplots(figsize=(7.2, 4.1))
        if ranked:
            names = [name for name, _ in ranked]
            counts = [quantity for _, quantity in ranked]
            sns.barplot(x=counts, y=names, orient='h', color=GREEN, ax=ax)
            ax.set_xlabel('Portions ordered')
            ax.set_ylabel('')
            ax.set_xlim(left=0)
            ax.xaxis.get_major_locator().set_params(integer=True)
            ax.bar_label(ax.containers[0], padding=4, color=DARK)
            ax.margins(x=.13)
            sns.despine(ax=ax, left=True)
        else:
            _empty(ax, 'No item sales yet')
        return _save(fig, 'top_items.png', chart_dir)


def orders_by_hour_chart(hours, chart_dir=CHART_DIR):
    with CHART_LOCK, sns.axes_style('whitegrid'):
        fig, ax = plt.subplots(figsize=(7.2, 4.1))
        if hours:
            sns.countplot(x=hours, color=BLUE, ax=ax, order=list(range(24)))
            ax.set_xlabel('Hour of day (project time zone)')
            ax.set_ylabel('Orders')
            ax.set_xticks(range(0, 24, 3), [f'{h:02d}:00' for h in range(0, 24, 3)])
            ax.yaxis.get_major_locator().set_params(integer=True)
            sns.despine(ax=ax, left=True)
        else:
            _empty(ax, 'No orders yet')
        return _save(fig, 'orders_by_hour.png', chart_dir)


def generate_charts(totals, hours, chart_dir=CHART_DIR):
    return top_items_chart(totals, chart_dir), orders_by_hour_chart(hours, chart_dir)
