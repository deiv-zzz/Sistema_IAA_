from django.test import TestCase
from django.contrib.auth.models import User

from .forms import RegistroForm, ReporteForm


class RegistroFormTests(TestCase):
    def test_normaliza_el_correo_al_guardar(self):
        form = RegistroForm(
            {
                "username": "nuevo_usuario",
                "email": "  Usuario@Example.com  ",
                "password1": "UnaClaveSegura123!",
                "password2": "UnaClaveSegura123!",
            }
        )

        self.assertTrue(form.is_valid(), form.errors)
        usuario = form.save()
        self.assertEqual(usuario.email, "usuario@example.com")

    def test_rechaza_un_correo_ya_registrado(self):
        User.objects.create_user(
            username="existente",
            email="usuario@example.com",
            password="UnaClaveSegura123!",
        )
        form = RegistroForm(
            {
                "username": "otro",
                "email": "Usuario@Example.com",
                "password1": "UnaClaveSegura456!",
                "password2": "UnaClaveSegura456!",
            }
        )

        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)


class ReporteFormTests(TestCase):
    def test_rechaza_titulo_vacio(self):
        form = ReporteForm(
            {
                "titulo": "   ",
                "descripcion": "Descripcion valida",
                "estado": "pendiente",
            }
        )

        self.assertFalse(form.is_valid())
        self.assertIn("titulo", form.errors)
