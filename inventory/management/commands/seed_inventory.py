"""Optional demo data. Never resets existing inventory or recipes."""
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from menu.models import Category, FoodItem
from inventory.models import Ingredient, Recipe

# name, category, demo price, [(ingredient, units, stock, reorder, per portion)]
DEMO = [
    ('Veg Sandwich', 'Snacks', '40', [('Bread slices', 'pc', '80', '12', '2'),
                                     ('Butter', 'kg', '1.5', '.2', '.010'),
                                     ('Cucumber', 'kg', '3', '.5', '.030')]),
    ('Tea', 'Beverages', '15', [('Milk', 'l', '4', '2', '.100'),
                                ('Sugar', 'kg', '2', '.5', '.010'),
                                ('Tea powder', 'kg', '.15', '.2', '.005')]),
    ('Samosa', 'Snacks', '20', [('Potato', 'kg', '8', '1', '.080'),
                                ('Flour', 'kg', '6', '1', '.040'),
                                ('Oil', 'l', '3', '.75', '.015')]),
    ('Aloo Poha', 'Snacks', '40', [('Poha', 'kg', '4', '1', '.080'),
                                   ('Potato', 'kg', '8', '1', '.040'),
                                   ('Oil', 'l', '3', '.75', '.010')]),
    ('Coffee', 'Beverages', '25', [('Milk', 'l', '4', '2', '.150'),
                                   ('Sugar', 'kg', '2', '.5', '.010'),
                                   ('Coffee powder', 'kg', '.6', '.1', '.010')]),
]


class Command(BaseCommand):
    help = 'Add sample ingredients and recipe links for matching menu items (no updates to existing data).'

    def add_arguments(self, parser):
        parser.add_argument('--create-menu', action='store_true',
                            help='Create missing sample menu foods in a local demo database only.')

    @transaction.atomic
    def handle(self, *args, **options):
        for name, category_name, price, lines in DEMO:
            foods = list(FoodItem.objects.filter(name__iexact=name))
            if not foods and options['create_menu']:
                category, _ = Category.objects.get_or_create(name=category_name)
                foods = [FoodItem.objects.create(name=name, category=category, price=Decimal(price))]
            if not foods:
                self.stdout.write(self.style.WARNING(f'Skipped {name}: no matching menu item.'))
                continue
            for food in foods:
                for ingredient_name, unit, stock, reorder, portion in lines:
                    ingredient, _ = Ingredient.objects.get_or_create(
                        name=ingredient_name, defaults={
                            'unit': unit, 'stock_qty': Decimal(stock),
                            'reorder_level': Decimal(reorder),
                        })
                    if ingredient.unit != unit:
                        self.stdout.write(self.style.WARNING(f'Skipped {ingredient.name}: existing unit differs.'))
                        continue
                    Recipe.objects.get_or_create(food=food, ingredient=ingredient,
                                                 defaults={'quantity_needed': Decimal(portion)})
        missing = FoodItem.objects.exclude(pk__in=Recipe.objects.values('food_id'))
        for food in missing:
            self.stdout.write(self.style.WARNING(f'No recipe yet: {food.name}; contact the menu owner.'))
        self.stdout.write(self.style.SUCCESS('Sample recipe links processed. Existing stock was preserved.'))
