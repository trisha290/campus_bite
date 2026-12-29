from decimal import Decimal as D

from django.contrib.auth import get_user_model
from django.db import transaction
from django.test import TestCase
from django.urls import reverse

from menu.models import Category, FoodItem
from .exceptions import OutOfStockException, InvalidCartQuantity
from .models import Ingredient, Recipe, StockEntry
from .services import ingredients_needed, find_shortages, deduct_stock


class InventoryTests(TestCase):
    def setUp(self):
        category = Category.objects.create(name='Snacks')
        self.sandwich = FoodItem.objects.create(name='Veg Sandwich', category=category, price=D('40'))
        self.toast = FoodItem.objects.create(name='Toast', category=category, price=D('20'))
        self.bread = Ingredient.objects.create(name='Bread', unit='pc', stock_qty=D('10'), reorder_level=D('3'))
        self.butter = Ingredient.objects.create(name='Butter', unit='kg', stock_qty=D('.050'), reorder_level=D('.020'))
        Recipe.objects.create(food=self.sandwich, ingredient=self.bread, quantity_needed=D('2'))
        Recipe.objects.create(food=self.sandwich, ingredient=self.butter, quantity_needed=D('.010'))
        Recipe.objects.create(food=self.toast, ingredient=self.bread, quantity_needed=D('1'))
        Recipe.objects.create(food=self.toast, ingredient=self.butter, quantity_needed=D('.005'))
        User = get_user_model()
        self.staff = User.objects.create_user(username='stockstaff', is_staff=True)
        self.student = User.objects.create_user(username='student')

    def test_ingredients_needed_combines_two_foods_and_key_types(self):
        needed = ingredients_needed({self.sandwich.pk: 2, str(self.toast.pk): 3})
        self.assertEqual(needed, {self.bread: D('7'), self.butter: D('.035')})

    def test_find_shortages_and_threshold(self):
        self.assertEqual(find_shortages({self.bread: D('11'), self.butter: D('.050')}), ['Bread'])
        self.bread.stock_qty = self.bread.reorder_level
        self.assertTrue(self.bread.is_low())

    def test_deduct_stock_preserves_decimal_precision(self):
        needed = ingredients_needed({self.sandwich.pk: 2, self.toast.pk: 3})
        deduct_stock(needed)
        self.bread.refresh_from_db()
        self.butter.refresh_from_db()
        self.assertEqual(self.bread.stock_qty, D('3'))
        self.assertEqual(self.butter.stock_qty, D('.015'))
        self.assertTrue(self.bread.is_low())

    def test_shortage_rolls_back_all_deductions(self):
        with self.assertRaises(OutOfStockException):
            deduct_stock({self.bread: D('2'), self.butter: D('.100')})
        self.bread.refresh_from_db()
        self.butter.refresh_from_db()
        self.assertEqual(self.bread.stock_qty, D('10'))
        self.assertEqual(self.butter.stock_qty, D('.050'))

    def test_outer_checkout_rollback(self):
        with self.assertRaises(RuntimeError):
            with transaction.atomic():
                deduct_stock({self.bread: D('2')})
                raise RuntimeError('Simulated later checkout failure')
        self.bread.refresh_from_db()
        self.assertEqual(self.bread.stock_qty, D('10'))

    def test_negative_cart_quantity_is_rejected(self):
        with self.assertRaises(InvalidCartQuantity):
            ingredients_needed({self.sandwich.pk: -2})

    def test_food_without_recipe_fails_safely(self):
        unknown = FoodItem.objects.create(name='Unconfigured item', category=self.sandwich.category, price=D('10'))
        with self.assertRaises(OutOfStockException) as error:
            ingredients_needed({unknown.pk: 1})
        self.assertIn('Unconfigured item', str(error.exception))

    def test_stock_in_updates_delivery_and_ingredient(self):
        self.client.force_login(self.staff)
        response = self.client.post(reverse('stock_in'), {
            'ingredient': self.bread.pk, 'quantity': '5.000',
            'supplier': 'Demo supplier', 'received_on': '2026-12-29',
        })
        self.assertRedirects(response, reverse('stock_list'))
        self.bread.refresh_from_db()
        self.assertEqual(self.bread.stock_qty, D('15'))
        self.assertEqual(StockEntry.objects.get().added_by, self.staff)

    def test_invalid_stock_in_does_not_change_data(self):
        self.client.force_login(self.staff)
        response = self.client.post(reverse('stock_in'), {
            'ingredient': self.bread.pk, 'quantity': '-5',
            'supplier': 'Demo supplier', 'received_on': '2026-12-29',
        })
        self.assertEqual(response.status_code, 200)
        self.bread.refresh_from_db()
        self.assertEqual(self.bread.stock_qty, D('10'))
        self.assertFalse(StockEntry.objects.exists())

    def test_staff_stock_view_and_low_stock_highlight(self):
        self.client.force_login(self.staff)
        self.butter.stock_qty = self.butter.reorder_level
        self.butter.save()
        response = self.client.get(reverse('stock_list'))
        self.assertContains(response, 'table-danger')
        self.assertContains(response, 'Reorder needed')
        self.assertContains(response, 'Butter')

    def test_students_cannot_view_or_submit_stock(self):
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(reverse('stock_list')).status_code, 302)
        self.assertEqual(self.client.post(reverse('stock_in'), {}).status_code, 302)
