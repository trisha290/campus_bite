"""Stock contract shared with Member 2's checkout."""
from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.core.exceptions import ValidationError
from .exceptions import InvalidCartQuantity, OutOfStockException
from .models import Ingredient, Recipe, StockEntry
from menu.models import FoodItem


def ingredients_needed(cart_dict):
    """Convert {food_id: portions} to {Ingredient: Decimal required}.

    Accept both integer IDs from Cart.as_dict() and string session keys.
    """
    quantities = {}
    for food_id, qty in cart_dict.items():
        try:
            key = int(food_id)
            amount = Decimal(str(qty))
            if key <= 0 or not amount.is_finite() or amount <= 0 or amount != amount.to_integral_value():
                raise ValueError
        except (ValueError, TypeError, InvalidOperation, OverflowError) as exc:
            raise InvalidCartQuantity('Cart quantities must be positive whole numbers.') from exc
        quantities[key] = quantities.get(key, Decimal('0')) + amount

    needed = {}
    recipes = list(Recipe.objects.filter(food_id__in=quantities).select_related('ingredient'))
    configured = {recipe.food_id for recipe in recipes}
    missing = set(quantities) - configured
    if missing:
        foods = FoodItem.objects.in_bulk(missing)
        labels = [f'{foods[pk].name} (recipe not configured)' if pk in foods else f'Unknown food #{pk}'
                  for pk in sorted(missing)]
        raise OutOfStockException(labels)
    for recipe in recipes:
        required = recipe.quantity_needed * quantities[recipe.food_id]
        needed[recipe.ingredient] = needed.get(recipe.ingredient, Decimal('0')) + required
    return needed


def find_shortages(needed):
    """Return names of ingredients whose current stock is insufficient."""
    fresh = Ingredient.objects.in_bulk([ingredient.pk for ingredient in needed])
    return [ingredient.name for ingredient, amount in needed.items()
            if ingredient.pk not in fresh or fresh[ingredient.pk].stock_qty < amount]


@transaction.atomic
def deduct_stock(needed):
    """Check all stock first, then deduct together or roll back everything.

    Call this INSIDE Member 2's outer checkout transaction.
    """
    locked = {item.pk: item for item in Ingredient.objects.select_for_update()
              .filter(pk__in=[ingredient.pk for ingredient in needed]).order_by('pk')}
    for amount in needed.values():
        if not isinstance(amount, Decimal) or not amount.is_finite() or amount < 0:
            raise InvalidCartQuantity('Required ingredient quantities must be nonnegative decimals.')
    shortages = [ingredient.name for ingredient, amount in needed.items()
                 if ingredient.pk not in locked or locked[ingredient.pk].stock_qty < amount]
    if shortages:
        raise OutOfStockException(shortages)

    for ingredient, amount in needed.items():
        current = locked[ingredient.pk]
        current.stock_qty -= amount
        current.save(update_fields=['stock_qty'])


@transaction.atomic
def record_stock_in(entry, user):
    """Save one validated StockEntry and increase ingredient stock together."""
    if not entry._state.adding:
        raise ValidationError("A saved delivery cannot be recorded twice.")
    entry.added_by = user
    entry.full_clean()
    current = Ingredient.objects.select_for_update().get(pk=entry.ingredient_id)
    current.stock_qty += entry.quantity
    current.full_clean()
    current.save(update_fields=['stock_qty'])
    entry.save()
    return entry
