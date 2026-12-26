from django.urls import path
from django.http import HttpResponse

urlpatterns = [
    path('', lambda request: HttpResponse(
        "<h1>Menu page coming soon (M1 work in progress)</h1>"
    ), name='menu_list'),
]