# CAMPUS BITE — Member 3: Inventory and Analytics

**Base:** trisha290/campus_bite, branch `m1-customer`, commit `7a44341dbbaf1d2898a329b5367aa9a8382bb6aa` (27 December 2026).

## What is included?

- Ingredient, Recipe, and StockEntry models; migration and Django admin registration.
- Exact team functions `ingredients_needed(cart_dict)`, `find_shortages(needed)`, `deduct_stock(needed)`.
- Role-protected inventory and stock-in form, low-stock highlighting, delivery history.
- Two Seaborn PNG charts: top five items (horizontal barplot) and orders by hour (countplot).
- NumPy hour-by-category matrix, busiest hour, and mean portions per hour.
- Superuser dashboard, CSV summary, empty-state handling, seed command and tests.

## 1. Run in VS Code (Windows)

1. Check out the Member 3 branch and open the folder that contains `manage.py` in VS Code.
2. Open Terminal → New Terminal. Python 3.12 or later is recommended for the team's Django 6.1 series.
3. Run the following (PowerShell; each line separately):

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py seed_inventory --create-menu
.\.venv\Scripts\python.exe manage.py runserver
```

The local superuser account is created by you; no login passwords are shipped. Use your own local test database. Do not run the demo seed command against a live/shared canteen database. Without `--create-menu`, the seed command only links the known demo recipes to matching existing menu names.

Open:
- http://127.0.0.1:8000/accounts/login/ — log in with the superuser.
- http://127.0.0.1:8000/admin/ — edit Ingredient and Recipe records, inspect or record deliveries.
- http://127.0.0.1:8000/inventory/ — inventory stock page. Tea powder is intentionally low in the demo.
- http://127.0.0.1:8000/inventory/stock-in/ — receive stock.
- http://127.0.0.1:8000/reports/dashboard/ — analytics. It is intentionally empty until Member 2's order records exist.
- http://127.0.0.1:8000/reports/export/ — download CSV.

No additional chart library is necessary. The two PNG files are generated whenever the analytics page is opened.

The original teammate settings use UTC; for Indian campus hours the team should agree to set `TIME_ZONE = 'Asia/Kolkata'` in `campus_bite/settings.py` before creating production/demo order data. Reports use Django's project timezone. Bootstrap comes from the teammate's existing CDN link.

## 2. Integration

The inventory, delivery and reporting pages use templates/inventory/shell.html and static/bite/.
The kitchen board link appears when the named order_board route is registered.
The inventory page includes search, stock filters and a stock-health ring.
Review changes to the shared base template and project URLs with the team before merging.

## 3. Model connections (Module 5)

| Model | Key fields | Relationship |
|---|---|---|
| Ingredient | name, unit, stock_qty, reorder_level | One ingredient belongs to many recipes |
| Recipe | food, ingredient, quantity_needed | Links Member 1's FoodItem to Ingredient |
| StockEntry | ingredient, quantity, supplier, received_on, added_by | One delivery belongs to an ingredient and a user |

`Recipe` has `unique_together = ('food', 'ingredient')`. This prevents duplicate ingredient links for the same food. A low-stock flag is true whenever current stock is **at or below** its reorder level. Stock quantities, reorder levels, and delivery quantities use three decimal places instead of two to prevent gram/millilitre deductions from being rounded away. Quantities must not be negative; recipe/delivery values must be positive.

StockEntry creation is done through `record_stock_in` (the stock-in form or Django admin), which increases stock and creates the delivery log together. Delivery records are append-only in admin to protect stock history from silent edits or deletion. Ingredient and Recipe support full CRUD through Django admin. This is a deliberate exception to the original eight-week guide's StockEntry edit/delete suggestion; if the professor requires those, implement a separate audited adjustment workflow together.

## 4. Member 2 handoff: checkout contract

```python
from inventory.services import ingredients_needed, find_shortages, deduct_stock
from campus_bite.exceptions import OutOfStockException
from django.db import transaction

# Member 1 already provides cart.as_dict() -> {integer_food_id: quantity}.
# Call from Member 2's checkout after checking FoodItem.is_available.
# The whole sequence must be in the SAME outer transaction:
with transaction.atomic():
    needed = ingredients_needed(cart.as_dict())
    shortages = find_shortages(needed)
    if shortages:
        raise OutOfStockException(shortages)
    # Member 2: create Order and all OrderItems here.
    deduct_stock(needed)  # rechecks locked stock and raises on failure
# Member 2: clear the cart only after the transaction succeeds.
```

Catch `OutOfStockException` outside the outer atomic block and show its message. It is the exact shared class from `campus_bite/exceptions.py`, also re-exported by `inventory/exceptions.py`. Any missing recipe fails safely using that exception; otherwise unconfigured food would silently bypass stock checking. Ensure every active menu item has a real recipe.

Example (2 sandwiches + 1 tea): bread 4 pieces, butter 0.020 kg, cucumber 0.060 kg, milk 0.100 l, sugar 0.010 kg, tea powder 0.005 kg. The service aggregates shared ingredients instead of deducting each food in isolation.

**Do not add duplicate Order models:** Member 2 will implement `orders.Order` and `orders.OrderItem` according to the agreed contract. Reports automatically use those models after they exist, provided migrations have been applied. Expected fields: Order.created_at/status and OrderItem.order/food/quantity. Orders marked cancelled (case insensitive) are excluded if such a state exists later. Cancellation/stock restoration are not implemented, per the four-week scope.

SQLite is used for the class project. Atomic transactions and rechecking protect the sequential demo, but simultaneous multi-user checkout and daily-token concurrency are NOT certified. Shared production use would need separate concurrency testing.

## 5. Reports (Module 7)

- Top 5 items: Python dictionary sums ordered portions by name; `sns.barplot` plots the largest five.
- Rush hours: one hour per non-cancelled Order; `sns.countplot` counts records (not line items) in each hour.
- NumPy: ndarray has 24 rows and one column per category. Cell = portions ordered that hour in that category. `sum(axis=1)` gives total portions by hour. `argmax` gives the first peak; `mean` returns mean portions per hourly bucket over the all-time dataset.
- The reports don't fabricate data before Member 2 integrates. Missing models and empty orders have a visible empty state and valid PNGs.
- Dashboard is superuser-only; inventory is available to staff and superusers. Generated chart files are local static assets containing aggregate counts. For deployment, use protected file delivery rather than publicly serving report PNGs. This project is a local classroom demo.

## 6. Test in VS Code

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test
```

Run these manual steps:
1. Add a new ingredient in Django admin (e.g. stock 5 kg, reorder 2 kg).
2. Set stock to exactly 2 kg and verify the inventory row is red.
3. Receive 3 kg via the stock-in form; verify stock becomes 5 kg and a delivery is logged.
4. Try -3 kg; verify the form rejects it and no delivery occurs.
5. Log in as a student and verify the inventory/dashboard URLs are not accessible.
6. Open analytics with no orders. Charts should show an intact empty state. Once Member 2 integrates, place real orders and re-open analytics to verify both charts with actual data.

| Test | Result at this delivery |
|---|---|
| Recipe totals, shortage detection and stock deduction | automated pass |
| Shortage rollback inside deduction | automated pass |
| Outer transaction rollback (simulated checkout failure) | automated pass |
| Low-stock boundary, delivery recording, invalid quantity, permissions | automated pass |
| TC-12 charts (empty + representative populated data) and matrix | automated pass using real chart code + representative test data |
| TC-06 actual checkout + out-of-stock rollback with Member 2 | pending M2 checkout |
| TC-12 with actual Order/OrderItem database records | pending M2 models |
| TC-07 concurrent ordering | team-declared known limitation, not PASS |
| TC-09 cancellation | out of scope |

## 7. Viva questions

- Why Decimal? Exact quantities compared and deducted without binary floating-point errors.
- Why Recipe as a separate model? A food uses many ingredients and one ingredient appears in many foods, with a quantity belonging to each pair.
- Why transaction.atomic()? If a database operation fails, related changes roll back together.
- Why dictionary? Use ingredient as key to accumulate total quantity required across all cart items.
- Why Matplotlib Agg? It can save figures on a headless Django server.
- Why two Seaborn charts? The manager can see what sells most and when to prepare for rush periods.
- Why NumPy? A matrix makes grouping by hour and category and finding totals straightforward.
