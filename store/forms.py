from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User


BOOTSTRAP_CLASS = "form-control"


class RegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=30, required=True)
    last_name = forms.CharField(max_length=30, required=True)

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email", "password1", "password2"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({"class": BOOTSTRAP_CLASS})

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email


class LoginForm(AuthenticationForm):
    username = forms.CharField(widget=forms.TextInput(attrs={"class": BOOTSTRAP_CLASS}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={"class": BOOTSTRAP_CLASS}))


class CheckoutForm(forms.Form):
    full_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={"class": BOOTSTRAP_CLASS}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={"class": BOOTSTRAP_CLASS}))
    phone = forms.CharField(max_length=20, widget=forms.TextInput(attrs={"class": BOOTSTRAP_CLASS}))
    address = forms.CharField(max_length=255, widget=forms.TextInput(attrs={"class": BOOTSTRAP_CLASS}))
    city = forms.CharField(max_length=100, widget=forms.TextInput(attrs={"class": BOOTSTRAP_CLASS}))
    state = forms.CharField(max_length=100, widget=forms.TextInput(attrs={"class": BOOTSTRAP_CLASS}))
    postal_code = forms.CharField(max_length=20, widget=forms.TextInput(attrs={"class": BOOTSTRAP_CLASS}))
