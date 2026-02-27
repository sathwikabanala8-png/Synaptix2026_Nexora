from django import forms
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

from .models import RescueReport


class RescueReportForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["injury_image"].required = True
        self.fields["injury_image"].label = "Injury Image (Required)"

    class Meta:
        model = RescueReport
        fields = [
            "reporter_name",
            "phone_number",
            "incident_type",
            "description",
            "location",
            "landmark",
            "latitude",
            "longitude",
            "gps_accuracy_m",
            "injury_image",
            "urgency",
        ]
        widgets = {
            "reporter_name": forms.TextInput(attrs={"placeholder": "Your name"}),
            "phone_number": forms.TextInput(attrs={"placeholder": "10-digit contact number"}),
            "description": forms.Textarea(attrs={"rows": 4, "placeholder": "Describe the animal's condition"}),
            "location": forms.TextInput(attrs={"placeholder": "Street, area, city"}),
            "landmark": forms.TextInput(attrs={"placeholder": "Nearby landmark (optional)"}),
            "latitude": forms.HiddenInput(),
            "longitude": forms.HiddenInput(),
            "gps_accuracy_m": forms.HiddenInput(),
            "injury_image": forms.ClearableFileInput(attrs={"accept": "image/*"}),
        }


class SignUpForm(forms.Form):
    full_name = forms.CharField(max_length=120)
    email = forms.EmailField()
    password = forms.CharField(widget=forms.PasswordInput)
    confirm_password = forms.CharField(widget=forms.PasswordInput)

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email=email).exists():
            raise ValidationError("An account with this email already exists.")
        return email

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")
        if password and confirm_password and password != confirm_password:
            raise ValidationError("Passwords do not match.")
        return cleaned_data


class LoginForm(forms.Form):
    email = forms.EmailField()
    password = forms.CharField(widget=forms.PasswordInput)
