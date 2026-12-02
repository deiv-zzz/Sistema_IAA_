from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from .forms import RegistroForm, ReporteForm
from .models import Reporte

def index(request):
    return render(request, "reportes/index.html")

def registro(request):
    if request.method == "POST":
        form = RegistroForm(request.POST)
        if form.is_valid():
            usuario = form.save()
            login(request, usuario)
            messages.success(request, "Tu cuenta fue creada correctamente.")
            return redirect("historial")
    else:
        form = RegistroForm()
    return render(request, "reportes/registro.html", {"form": form})

@login_required
def historial(request):
    reportes = Reporte.objects.filter(usuario=request.user)
    return render(request, "reportes/historial.html", {"reportes": reportes})

@login_required
def crear_reporte(request):
    form = ReporteForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        reporte = form.save(commit=False)
        reporte.usuario = request.user
        reporte.save()
        messages.success(request, "Reporte creado.")
        return redirect("historial")
    return render(request, "reportes/formulario_reporte.html", {"form": form, "titulo": "Nuevo reporte"})

@login_required
def modificar_reporte(request, pk):
    reporte = get_object_or_404(Reporte, pk=pk, usuario=request.user)
    form = ReporteForm(request.POST or None, instance=reporte)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Reporte actualizado.")
        return redirect("historial")
    return render(request, "reportes/formulario_reporte.html", {"form": form, "titulo": "Modificar reporte"})

@login_required
def eliminar_reporte(request, pk):
    reporte = get_object_or_404(Reporte, pk=pk, usuario=request.user)
    if request.method == "POST":
        reporte.delete()
        messages.success(request, "Reporte eliminado.")
        return redirect("historial")
    return render(request, "reportes/confirmar_eliminacion.html", {"reporte": reporte})
