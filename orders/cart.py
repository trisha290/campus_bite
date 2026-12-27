from decimal import Decimal
from menu.models import FoodItem


class Cart:
    def __init__(self, request):
        """Initialize the cart using Django's session storage."""
        self.session = request.session
        cart = self.session.get('cart')
        if not cart:
            # If no cart exists in this session, initialize an empty dictionary
            cart = self.session['cart'] = {}
        self.cart = cart

    def add(self, food_id, qty=1):
        """Add a food item to the cart or increase its quantity."""
        food_id = str(food_id)
        qty = int(qty)
        if food_id in self.cart:
            self.cart[food_id] += qty
        else:
            self.cart[food_id] = qty
        self.save()

    def set_quantity(self, food_id, qty):
        """Set a specific quantity for a food item. If qty <= 0, remove it."""
        food_id = str(food_id)
        qty = int(qty)
        if qty <= 0:
            self.remove(food_id)
        else:
            self.cart[food_id] = qty
            self.save()

    def remove(self, food_id):
        """Remove a food item from the cart entirely."""
        food_id = str(food_id)
        if food_id in self.cart:
            del self.cart[food_id]
            self.save()

    def clear(self):
        """Empty the cart completely."""
        self.session['cart'] = {}
        self.save()

    def is_empty(self):
        """Check if the cart contains no items."""
        return len(self.cart) == 0

    def lines(self):
        """
        Fetch FoodItem objects from DB for all IDs in the cart.
        Returns a list of dicts: [{'food': <FoodItem>, 'quantity': int, 'subtotal': Decimal}, ...]
        """
        food_ids = self.cart.keys()
        foods = FoodItem.objects.filter(id__in=food_ids)
        result = []

        for food in foods:
            qty = self.cart[str(food.id)]
            subtotal = food.price * qty
            result.append({
                'food': food,
                'quantity': qty,
                'subtotal': subtotal
            })
        return result

    def total(self):
        """Calculate the grand total price of all items in the cart."""
        return sum(item['subtotal'] for item in self.lines())

    def as_dict(self):
        """Returns cart items as {food_id: quantity} for M2 checkout & M3 stock check."""
        return {int(k): v for k, v in self.cart.items()}

    def save(self):
        """Mark the session as modified so Django saves the changes."""
        self.session.modified = True