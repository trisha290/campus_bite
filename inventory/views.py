from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.core.exceptions import ValidationError
from django.shortcuts import redirect, render
from django.urls import reverse_lazy

from .forms import StockEntryForm
from .models import Ingredient, StockEntry, Recipe
from .services import record_stock_in

staff_required = user_passes_test(
    lambda user: user.is_active and user.is_staff, login_url=reverse_lazy('login')
)


@staff_required
def stock_list(request):
    ingredients = list(Ingredient.objects.all())
    low_stock = [ingredient for ingredient in ingredients if ingredient.is_low()]
    return render(request, 'inventory/stock_list.html', {
        'ingredients': ingredients, 'low_count': len(low_stock),
        'healthy_count': len(ingredients) - len(low_stock),
        'recipe_count': Recipe.objects.count(),
        'recent_entries': StockEntry.objects.select_related('ingredient', 'added_by')[:8],
    })


@staff_required
def stock_in(request):
    form = StockEntryForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        try:
            entry = record_stock_in(form.save(commit=False), request.user)
        except ValidationError as exc:
            form.add_error(None, "; ".join(exc.messages))
        else:
            messages.success(request, f'Stock received: {entry.quantity} {entry.ingredient.unit} of {entry.ingredient.name}.')
            return redirect('stock_list')
    return render(request, 'inventory/stock_in_form.html', {'form': form})
