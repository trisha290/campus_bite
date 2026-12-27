from decimal import Decimal
from django.test import TestCase, RequestFactory
from django.contrib.sessions.middleware import SessionMiddleware
from menu.models import Category, FoodItem
from orders.cart import Cart


class CartTestCase(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.category = Category.objects.create(name="Snacks")
        self.food = FoodItem.objects.create(
            name="Aloo Poha",
            category=self.category,
            price=Decimal("40.00")
        )

    def test_cart_operations(self):
        # 1. Create a request with real Django session support
        request = self.factory.get('/')
        middleware = SessionMiddleware(lambda r: None)
        middleware.process_request(request)
        request.session.save()

        # 2. Initialize cart and add 2 items (40 x 2 = 80)
        cart = Cart(request)
        cart.add(self.food.id, qty=2)

        # 3. Assertions
        self.assertEqual(cart.total(), Decimal("80.00"))
        self.assertEqual(len(cart.lines()), 1)
        self.assertFalse(cart.is_empty())

        print(f"\n==========================================")
        print(f" SUCCESS: Cart calculated Total = Rs. {cart.total()}")
        print(f"==========================================")