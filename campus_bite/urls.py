from django.contrib import admin
from django.urls import path, include
from accounts.views import role_redirect_view

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', role_redirect_view, name='home'),
    path('accounts/', include('accounts.urls')),
    path('menu/', include('menu.urls')),
    # Member 2 will add:  path('orders/', include('orders.urls')),
    # Member 3 will add:  path('inventory/', include('inventory.urls')),
    # Member 3 will add:  path('reports/', include('reports.urls')),
]