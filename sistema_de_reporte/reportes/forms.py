from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction
from django.db.models import Q

from .models import Comentario, Grupo, Perfil, Reporte

User = get_user_model()


def _nombre(usuario):
    return usuario.get_full_name() or usuario.get_username()


def _estilizar(form):
    """Aplica las clases de Bootstrap 5 a todos los campos."""
    for campo in form.fields.values():
        widget = campo.widget
        if isinstance(widget, forms.CheckboxInput):
            clase = "form-check-input"
        elif isinstance(widget, forms.Select):  # incluye SelectMultiple
            clase = "form-select"
        else:
            clase = "form-control"
        widget.attrs["class"] = clase


class UsuarioChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        return _nombre(obj)


class UsuarioMultipleChoiceField(forms.ModelMultipleChoiceField):
    def label_from_instance(self, obj):
        return _nombre(obj)


class ReporteForm(forms.ModelForm):
    alumno = UsuarioChoiceField(queryset=User.objects.none(), label="Alumno")

    class Meta:
        model = Reporte
        fields = ("alumno", "tipo", "titulo", "descripcion", "estado")
        widgets = {
            "titulo": forms.TextInput(attrs={"placeholder": "Titulo del reporte"}),
            "descripcion": forms.Textarea(attrs={"rows": 4}),
        }

    def __init__(self, *args, maestro=None, **kwargs):
        super().__init__(*args, **kwargs)
        filtro = Q(perfil__rol=Perfil.ALUMNO, perfil__grupo__maestros=maestro)
        if self.instance.pk and self.instance.alumno_id:
            filtro |= Q(pk=self.instance.alumno_id)
        self.fields["alumno"].queryset = User.objects.filter(filtro).distinct().order_by("first_name", "username")
        _estilizar(self)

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


class ComentarioForm(forms.ModelForm):
    class Meta:
        model = Comentario
        fields = ("texto",)
        widgets = {"texto": forms.Textarea(attrs={"rows": 3, "placeholder": "Escribe tu comentario..."})}
        labels = {"texto": "Comentario"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _estilizar(self)

    def clean_texto(self):
        texto = self.cleaned_data["texto"].strip()
        if not texto:
            raise forms.ValidationError("El comentario no puede estar vacio.")
        return texto


class CuentaForm(UserCreationForm):
    """Formulario del administrador para crear cuentas de cualquier rol."""
    email = forms.EmailField(label="Correo electronico", required=True)
    rol = forms.ChoiceField(label="Tipo de cuenta", choices=Perfil.ROLES)
    grupo = forms.ModelChoiceField(
        queryset=Grupo.objects.all(), required=False, label="Grupo (solo alumnos)"
    )
    tutor = UsuarioChoiceField(
        queryset=User.objects.filter(perfil__rol=Perfil.TUTOR).order_by("first_name", "username"),
        required=False,
        label="Tutor (solo alumnos)",
    )
    grupos_asignados = forms.ModelMultipleChoiceField(
        queryset=Grupo.objects.all(), required=False, label="Grupos que atiende (solo maestros)"
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "first_name", "last_name", "email")
        labels = {"first_name": "Nombre(s)", "last_name": "Apellidos"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["first_name"].required = True
        self.fields["last_name"].required = True
        self.order_fields([
            "rol", "username", "first_name", "last_name", "email",
            "password1", "password2", "grupo", "tutor", "grupos_asignados",
        ])
        _estilizar(self)

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Ya existe una cuenta con este correo.")
        return email

    def clean(self):
        datos = super().clean()
        if datos.get("rol") == Perfil.ALUMNO and not datos.get("grupo"):
            self.add_error("grupo", "Un alumno debe pertenecer a un grupo.")
        return datos

    @transaction.atomic
    def save(self, commit=True):
        usuario = super().save(commit=False)
        usuario.email = self.cleaned_data["email"]
        usuario.save()
        rol = self.cleaned_data["rol"]
        es_alumno = rol == Perfil.ALUMNO
        Perfil.objects.create(
            usuario=usuario,
            rol=rol,
            grupo=self.cleaned_data["grupo"] if es_alumno else None,
            tutor=self.cleaned_data["tutor"] if es_alumno else None,
        )
        if rol == Perfil.MAESTRO:
            for grupo in self.cleaned_data["grupos_asignados"]:
                grupo.maestros.add(usuario)
        return usuario


class GrupoForm(forms.ModelForm):
    maestros = UsuarioMultipleChoiceField(
        queryset=User.objects.filter(perfil__rol=Perfil.MAESTRO).order_by("first_name", "username"),
        required=False,
        label="Maestros del grupo",
    )

    class Meta:
        model = Grupo
        fields = ("nombre", "maestros")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _estilizar(self)
