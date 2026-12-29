from django.urls import path
from . import views

urlpatterns = [
    path('', views.stock_list, name='stock_list'),
    path('stock-in/', views.stock_in, name='stock_in'),
]
