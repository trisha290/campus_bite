from django import forms
from django.contrib.auth.models import User


class StudentRegistrationForm(forms.ModelForm):
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Password (6-12 characters)'
        })
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Confirm Password'
        })
    )

    class Meta:
        model = User
        fields = ['username', 'email']
        widgets = {
            'username': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Username'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'College Email (e.g. name@college.edu)'
            }),
        }

    def clean_email(self):
        email = self.cleaned_data.get('email', '').lower()
        if not (email.endswith('.edu') or email.endswith('.ac.in')):
            raise forms.ValidationError(
                "Please use your college email address ending in .edu or .ac.in"
            )
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("This email is already registered.")
        return email

    def clean_username(self):
        username = self.cleaned_data.get('username', '')
        if username.startswith('_') or username.startswith('@'):
            raise forms.ValidationError("Username cannot start with _ or @")
        return username

    def clean(self):
        cleaned_data = super().clean()
        p1 = cleaned_data.get('password')
        p2 = cleaned_data.get('confirm_password')

        if p1 and (len(p1) < 6 or len(p1) > 12):
            self.add_error('password', "Password must be between 6 and 12 characters.")
        if p1 and p2 and p1 != p2:
            self.add_error('confirm_password', "Passwords do not match.")
        return cleaned_data