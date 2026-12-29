from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='reports_home'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('export/', views.export_csv, name='export_csv'),
]
