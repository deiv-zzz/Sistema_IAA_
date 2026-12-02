from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Reporte


class RegistroForm(UserCreationForm):
    email = forms.EmailField(
        required=True,
        label="Correo electronico",
        widget=forms.EmailInput(
            attrs={
                "class": "form-control",
                "placeholder": "correo@example.com",
            }
        ),
    )

    class Meta:
        model = User
        fields = ("username", "email", "password1", "password2")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update(
            {"class": "form-control", "placeholder": "Nombre de usuario"}
        )
        self.fields["password1"].widget.attrs["class"] = "form-control"
        self.fields["password2"].widget.attrs["class"] = "form-control"

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Ya existe una cuenta con este correo.")
        return email

    def save(self, commit=True):
        usuario = super().save(commit=False)
        usuario.email = self.cleaned_data["email"]
        if commit:
            usuario.save()
        return usuario


class ReporteForm(forms.ModelForm):
    class Meta:
        model = Reporte
        fields = ("titulo", "descripcion", "estado")
        widgets = {
            "titulo": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Titulo del reporte"}
            ),
            "descripcion": forms.Textarea(attrs={"class": "form-control", "rows": 4}),
            "estado": forms.Select(attrs={"class": "form-select"}),
        }

    def clean_titulo(self):
        titulo = self.cleaned_data["titulo"].strip()
        if not titulo:
            raise forms.ValidationError("El titulo no puede estar vacio.")
        return titulo

    def clean_descripcion(self):
        descripcion = self.cleaned_data["descripcion"].strip()
        if not descripcion:
            raise forms.ValidationError("La descripcion no puede estar vacia.")
        return descripcion
