from django.contrib import admin
from .models import Ingredient, Recipe, StockEntry
from .services import record_stock_in


@admin.register(Ingredient)
class IngredientAdmin(admin.ModelAdmin):
    list_display = ('name', 'unit', 'stock_qty', 'reorder_level', 'low_stock')
    list_filter = ('unit',)
    search_fields = ('name',)

    @admin.display(boolean=True, description='Low stock')
    def low_stock(self, obj):
        return obj.is_low()


@admin.register(Recipe)
class RecipeAdmin(admin.ModelAdmin):
    list_display = ('food', 'ingredient', 'quantity_needed')
    list_filter = ('food__category', 'ingredient')
    search_fields = ('food__name', 'ingredient__name')
    autocomplete_fields = ('ingredient',)


@admin.register(StockEntry)
class StockEntryAdmin(admin.ModelAdmin):
    list_display = ('ingredient', 'quantity', 'supplier', 'received_on', 'added_by')
    list_filter = ('received_on', 'ingredient')
    search_fields = ('ingredient__name', 'supplier')
    readonly_fields = ('added_by',)

    def get_readonly_fields(self, request, obj=None):
        # Delivery logs are append-only so editing yesterday's delivery cannot
        # silently change today's stock after ingredients have been consumed.
        if obj:
            return ('ingredient', 'quantity', 'supplier', 'received_on', 'added_by')
        return self.readonly_fields

    def has_delete_permission(self, request, obj=None):
        return False

    def save_model(self, request, obj, form, change):
        if not change:
            record_stock_in(obj, request.user)
