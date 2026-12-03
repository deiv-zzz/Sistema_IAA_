from datetime import date

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import ComentarioForm, CuentaForm, GrupoForm, ReporteForm
from .models import Asistencia, Grupo, Perfil, Reporte
from .permisos import rol_de, rol_requerido

User = get_user_model()


# ---------------------------------------------------------------- general

def index(request):
    return render(request, "reportes/index.html")


def panel(request):
    """Redirige a cada usuario a su panel según el rol."""
    if not request.user.is_authenticated:
        return redirect("login")
    destino = {
        Perfil.ALUMNO: "panel_alumno",
        Perfil.TUTOR: "panel_alumno",  # el tutor reutiliza el panel del alumno
        Perfil.MAESTRO: "panel_maestro",
        Perfil.ADMINISTRADOR: "panel_admin",
    }.get(rol_de(request.user))
    if destino is None:
        return render(request, "reportes/sin_rol.html", status=403)
    return redirect(destino)


# ------------------------------------------------- alumno (y tutor, reutilizado)

def _alumno_objetivo(request):
    """
    Devuelve (alumno, tutorados). Un alumno se ve a sí mismo; un tutor ve al
    tutorado indicado en ?alumno=<id> (o al primero si no se indica).
    """
    if rol_de(request.user) == Perfil.ALUMNO:
        return request.user, []
    tutorados = list(
        User.objects.filter(perfil__rol=Perfil.ALUMNO, perfil__tutor=request.user)
        .order_by("first_name", "username")
    )
    pedido = request.GET.get("alumno") or request.POST.get("alumno")
    if pedido:
        if not pedido.isdigit():
            raise Http404
        for t in tutorados:
            if t.pk == int(pedido):
                return t, tutorados
        raise Http404
    return (tutorados[0] if tutorados else None), tutorados


def _contexto_alumno(request, **extra):
    alumno, tutorados = _alumno_objetivo(request)
    es_tutor = rol_de(request.user) == Perfil.TUTOR
    contexto = {
        "alumno": alumno,
        "tutorados": tutorados,
        "es_tutor": es_tutor,
        "alumno_qs": f"?alumno={alumno.pk}" if (es_tutor and alumno) else "",
    }
    contexto.update(extra)
    return contexto


@rol_requerido(Perfil.ALUMNO, Perfil.TUTOR)
def panel_alumno(request):
    ctx = _contexto_alumno(request, seccion="inicio")
    alumno = ctx["alumno"]
    if alumno:
        reportes = Reporte.objects.filter(alumno=alumno)
        ctx.update(
            total_reportes=reportes.count(),
            pendientes=reportes.exclude(estado="resuelto").count(),
            total_faltas=Asistencia.objects.filter(alumno=alumno, presente=False).count(),
            ultimos=reportes.select_related("usuario")[:5],
        )
    return render(request, "reportes/panel_alumno.html", ctx)


@rol_requerido(Perfil.ALUMNO, Perfil.TUTOR)
def ver_reportes(request):
    ctx = _contexto_alumno(request, seccion="reportes")
    alumno = ctx["alumno"]
    ctx["reportes"] = (
        Reporte.objects.filter(alumno=alumno).select_related("usuario") if alumno else []
    )
    return render(request, "reportes/ver_reportes.html", ctx)


@rol_requerido(Perfil.ALUMNO, Perfil.TUTOR)
def ver_faltas(request):
    ctx = _contexto_alumno(request, seccion="faltas")
    alumno = ctx["alumno"]
    if alumno:
        registros = Asistencia.objects.filter(alumno=alumno).select_related("grupo")
        total = registros.count()
        faltas = registros.filter(presente=False)
        num_faltas = faltas.count()
        ctx.update(
            faltas=faltas,
            total_faltas=num_faltas,
            total_listas=total,
            porcentaje_asistencia=round(100 * (total - num_faltas) / total) if total else None,
        )
    return render(request, "reportes/ver_faltas.html", ctx)


def _puede_ver_reporte(user, reporte):
    rol = rol_de(user)
    if rol == Perfil.ADMINISTRADOR:
        return True
    if rol == Perfil.ALUMNO:
        return reporte.alumno_id == user.pk
    if rol == Perfil.MAESTRO:
        return reporte.usuario_id == user.pk
    if rol == Perfil.TUTOR:
        return bool(reporte.alumno_id) and Perfil.objects.filter(
            usuario_id=reporte.alumno_id, tutor=user
        ).exists()
    return False


@rol_requerido(Perfil.ALUMNO, Perfil.TUTOR, Perfil.MAESTRO, Perfil.ADMINISTRADOR)
def detalle_reporte(request, pk):
    """Muestra un reporte con sus comentarios y permite agregar uno nuevo."""
    reporte = get_object_or_404(Reporte.objects.select_related("usuario", "alumno"), pk=pk)
    if not _puede_ver_reporte(request.user, reporte):
        raise PermissionDenied
    rol = rol_de(request.user)
    form = ComentarioForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        comentario = form.save(commit=False)
        comentario.reporte = reporte
        comentario.autor = request.user
        comentario.save()
        messages.success(request, "Comentario agregado.")
        return redirect(request.path)
    es_tutor = rol == Perfil.TUTOR
    ctx = {
        "reporte": reporte,
        "comentarios": reporte.comentarios.select_related("autor"),
        "form": form,
        "alumno": reporte.alumno,
        "es_tutor": es_tutor,
        "alumno_qs": f"?alumno={reporte.alumno_id}" if es_tutor else "",
        "es_vista_alumno": rol in (Perfil.ALUMNO, Perfil.TUTOR),
    }
    return render(request, "reportes/detalle_reporte.html", ctx)


# ------------------------------------------------------------------ maestro

@rol_requerido(Perfil.MAESTRO)
def panel_maestro(request):
    grupos = request.user.grupos_asignados.all()
    ctx = {
        "grupos": grupos,
        "total_reportes": Reporte.objects.filter(usuario=request.user).count(),
        "hoy": timezone.localdate(),
    }
    return render(request, "reportes/panel_maestro.html", ctx)


@rol_requerido(Perfil.MAESTRO)
def historial(request):
    reportes = Reporte.objects.filter(usuario=request.user).select_related("alumno")
    return render(request, "reportes/historial.html", {"reportes": reportes})


@rol_requerido(Perfil.MAESTRO)
def crear_reporte(request):
    form = ReporteForm(request.POST or None, maestro=request.user)
    if request.method == "POST" and form.is_valid():
        reporte = form.save(commit=False)
        reporte.usuario = request.user
        reporte.save()
        messages.success(request, "Reporte creado.")
        return redirect("historial")
    return render(
        request,
        "reportes/formulario.html",
        {"form": form, "titulo": "Nuevo reporte", "cancelar": "historial"},
    )


@rol_requerido(Perfil.MAESTRO)
def modificar_reporte(request, pk):
    reporte = get_object_or_404(Reporte, pk=pk, usuario=request.user)
    form = ReporteForm(request.POST or None, instance=reporte, maestro=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Reporte actualizado.")
        return redirect("historial")
    return render(
        request,
        "reportes/formulario.html",
        {"form": form, "titulo": "Modificar reporte", "cancelar": "historial"},
    )


@rol_requerido(Perfil.MAESTRO)
def eliminar_reporte(request, pk):
    reporte = get_object_or_404(Reporte, pk=pk, usuario=request.user)
    if request.method == "POST":
        reporte.delete()
        messages.success(request, "Reporte eliminado.")
        return redirect("historial")
    return render(request, "reportes/confirmar_eliminacion.html", {"reporte": reporte})


@rol_requerido(Perfil.MAESTRO)
def lista_grupos(request):
    return render(
        request,
        "reportes/pasar_lista_grupos.html",
        {"grupos": request.user.grupos_asignados.all(), "hoy": timezone.localdate()},
    )


def _fecha(valor):
    try:
        return date.fromisoformat(valor)
    except (TypeError, ValueError):
        return timezone.localdate()


@rol_requerido(Perfil.MAESTRO)
def pasar_lista(request, grupo_id):
    grupo = get_object_or_404(Grupo, pk=grupo_id, maestros=request.user)
    alumnos = list(
        User.objects.filter(perfil__rol=Perfil.ALUMNO, perfil__grupo=grupo)
        .order_by("first_name", "last_name", "username")
    )
    hoy = timezone.localdate()

    if request.method == "POST":
        fecha = _fecha(request.POST.get("fecha"))
        if fecha > hoy:
            messages.error(request, "No puedes pasar lista en una fecha futura.")
        else:
            presentes = set(request.POST.getlist("presentes"))
            with transaction.atomic():
                for alumno in alumnos:
                    Asistencia.objects.update_or_create(
                        alumno=alumno,
                        grupo=grupo,
                        fecha=fecha,
                        defaults={
                            "presente": str(alumno.pk) in presentes,
                            "registrado_por": request.user,
                        },
                    )
            faltas = sum(1 for a in alumnos if str(a.pk) not in presentes)
            messages.success(
                request,
                f"Lista del {fecha:%d/%m/%Y} guardada: {len(alumnos) - faltas} presentes, {faltas} faltas.",
            )
            return redirect(f"{request.path}?fecha={fecha.isoformat()}")
    else:
        fecha = _fecha(request.GET.get("fecha"))

    guardados = {
        a.alumno_id: a.presente
        for a in Asistencia.objects.filter(grupo=grupo, fecha=fecha)
    }
    filas = [{"alumno": a, "presente": guardados.get(a.pk, True)} for a in alumnos]
    return render(
        request,
        "reportes/pasar_lista.html",
        {
            "grupo": grupo,
            "fecha": fecha,
            "hoy": hoy,
            "filas": filas,
            "ya_guardada": bool(guardados),
        },
    )


# ------------------------------------------------------------ administrador

@rol_requerido(Perfil.ADMINISTRADOR)
def panel_admin(request):
    conteo = {r: Perfil.objects.filter(rol=r).count() for r, _ in Perfil.ROLES}
    ctx = {
        "conteo": conteo,
        "total_superusuarios": User.objects.filter(is_superuser=True).count(),
        "total_grupos": Grupo.objects.count(),
    }
    return render(request, "reportes/panel_admin.html", ctx)


@rol_requerido(Perfil.ADMINISTRADOR)
def cuentas(request):
    usuarios = User.objects.select_related("perfil", "perfil__grupo").order_by("username")
    filtro = request.GET.get("rol")
    if filtro in dict(Perfil.ROLES):
        usuarios = usuarios.filter(perfil__rol=filtro)
    return render(
        request,
        "reportes/cuentas.html",
        {"usuarios": usuarios, "roles": Perfil.ROLES, "filtro": filtro},
    )


@rol_requerido(Perfil.ADMINISTRADOR)
def crear_cuenta(request):
    form = CuentaForm(request.POST or None, initial={"rol": request.GET.get("rol", Perfil.ALUMNO)})
    if request.method == "POST" and form.is_valid():
        usuario = form.save()
        messages.success(request, f"Cuenta «{usuario.username}» creada.")
        return redirect("cuentas")
    return render(
        request,
        "reportes/formulario.html",
        {"form": form, "titulo": "Nueva cuenta", "cancelar": "cuentas", "es_cuenta": True},
    )


@rol_requerido(Perfil.ADMINISTRADOR)
def grupos(request):
    return render(request, "reportes/grupos.html", {"grupos": Grupo.objects.prefetch_related("maestros")})


@rol_requerido(Perfil.ADMINISTRADOR)
def crear_grupo(request):
    form = GrupoForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Grupo creado.")
        return redirect("grupos")
    return render(
        request,
        "reportes/formulario.html",
        {"form": form, "titulo": "Nuevo grupo", "cancelar": "grupos"},
    )
