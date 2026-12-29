from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

UNIT_CHOICES = (('kg', 'Kilogram'), ('l', 'Litre'), ('pc', 'Piece'))
ZERO = Decimal('0.000')
MIN_QUANTITY = Decimal('0.001')


class Ingredient(models.Model):
    name = models.CharField(max_length=80, unique=True)
    unit = models.CharField(max_length=3, choices=UNIT_CHOICES)
    # Three decimal places allow 1 gram / 1 millilitre recipe deductions.
    stock_qty = models.DecimalField(max_digits=10, decimal_places=3, default=ZERO,
                                    validators=[MinValueValidator(ZERO)])
    reorder_level = models.DecimalField(max_digits=10, decimal_places=3, default=ZERO,
                                        validators=[MinValueValidator(ZERO)])

    class Meta:
        ordering = ['name']
        constraints = [
            models.CheckConstraint(condition=models.Q(stock_qty__gte=0), name='ingredient_stock_nonnegative'),
            models.CheckConstraint(condition=models.Q(reorder_level__gte=0), name='ingredient_reorder_nonnegative'),
        ]

    def is_low(self):
        return self.stock_qty <= self.reorder_level

    def __str__(self):
        return self.name


class Recipe(models.Model):
    food = models.ForeignKey('menu.FoodItem', on_delete=models.CASCADE)
    ingredient = models.ForeignKey(Ingredient, on_delete=models.PROTECT)
    quantity_needed = models.DecimalField(max_digits=8, decimal_places=3,
                                         validators=[MinValueValidator(MIN_QUANTITY)])

    class Meta:
        unique_together = ('food', 'ingredient')
        constraints = [
            models.CheckConstraint(condition=models.Q(quantity_needed__gt=0), name='recipe_quantity_positive'),
        ]

    def __str__(self):
        return f'{self.food.name}: {self.ingredient.name} ({self.quantity_needed} {self.ingredient.unit})'


class StockEntry(models.Model):
    ingredient = models.ForeignKey(Ingredient, on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=10, decimal_places=3,
                                   validators=[MinValueValidator(MIN_QUANTITY)])
    supplier = models.CharField(max_length=80)
    received_on = models.DateField(default=timezone.localdate)
    added_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)

    class Meta:
        ordering = ['-received_on', '-pk']
        verbose_name_plural = 'Stock entries'
        constraints = [
            models.CheckConstraint(condition=models.Q(quantity__gt=0), name='stock_entry_quantity_positive'),
        ]

    def __str__(self):
        return f'{self.ingredient.name}: +{self.quantity} {self.ingredient.unit}'
