from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

from .models import Perfil


def rol_de(user):
    """Devuelve el rol de un usuario. Un superusuario siempre cuenta como administrador."""
    if not user.is_authenticated:
        return None
    if user.is_superuser:
        return Perfil.ADMINISTRADOR
    perfil = getattr(user, "perfil", None)
    return perfil.rol if perfil else None


def rol_requerido(*roles):
    """Exige sesión iniciada y que el rol del usuario esté entre `roles` (si no, 403)."""
    def decorador(vista):
        @login_required
        @wraps(vista)
        def envoltura(request, *args, **kwargs):
            if rol_de(request.user) not in roles:
                raise PermissionDenied
            return vista(request, *args, **kwargs)
        return envoltura
    return decorador
