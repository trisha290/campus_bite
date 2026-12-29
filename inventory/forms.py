from django import forms
from .models import StockEntry


class StockEntryForm(forms.ModelForm):
    class Meta:
        model = StockEntry
        fields = ['ingredient', 'quantity', 'supplier', 'received_on']
        widgets = {
            'ingredient': forms.Select(attrs={'class': 'form-select'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.001', 'min': '0.001'}),
            'supplier': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Supplier name'}),
            'received_on': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}, format='%Y-%m-%d'),
        }
