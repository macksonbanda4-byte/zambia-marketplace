from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import SellerUser, ProductListing


class SellerRegistrationForm(UserCreationForm):
    class Meta:
        model = SellerUser
        fields = [
            "username",
            "business_name",
            "email",
            "phone",
            "whatsapp_number",
            "city",
        ]
        widgets = {
            "username": forms.TextInput(attrs={"class": "form-control", "placeholder": "Choose a username"}),
            "business_name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Shop or Business Name (optional)"}),
            "email": forms.EmailInput(attrs={"class": "form-control", "placeholder": "you@example.com"}),
            "phone": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. 0977123456"}),
            "whatsapp_number": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. 260977123456 (optional)"}),
            "city": forms.Select(attrs={"class": "form-select"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name in ("password1", "password2"):
            if field_name in self.fields:
                self.fields[field_name].widget.attrs["class"] = "form-control"


class SellerLoginForm(AuthenticationForm):
    username = forms.CharField(
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Username"})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control", "placeholder": "Password"})
    )


class ProductListingForm(forms.ModelForm):
    class Meta:
        model = ProductListing
        fields = [
            "category",
            "title",
            "price",
            "is_negotiable",
            "condition",
            "city",
            "area",
            "description",
            "main_image",
        ]
        widgets = {
            "category": forms.Select(attrs={"class": "form-select"}),
            "title": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. 5kW Hybrid Solar Inverter + 5.12kWh Lithium Battery"}),
            "price": forms.NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0", "placeholder": "Price in ZMW (K)"}),
            "is_negotiable": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "condition": forms.Select(attrs={"class": "form-select"}),
            "city": forms.Select(attrs={"class": "form-select"}),
            "area": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. Munali, Kabulonga, Woodlands"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 4, "placeholder": "Describe specifications, warranty, delivery options..."}),
            "main_image": forms.ClearableFileInput(attrs={"class": "form-control", "accept": "image/*"}),
        }
class SellerProfileForm(forms.ModelForm):
    class Meta:
        model = SellerUser
        fields = [
            "business_name",
            "email",
            "phone",
            "whatsapp_number",
            "city",
        ]
        widgets = {
            "business_name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Shop or Business Name (optional)"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "phone": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. 0977123456"}),
            "whatsapp_number": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. 260977123456"}),
            "city": forms.Select(attrs={"class": "form-select"}),
        }
