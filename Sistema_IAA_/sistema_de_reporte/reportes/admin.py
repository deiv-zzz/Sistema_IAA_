from django.contrib import admin
from .models import Reporte

@admin.register(Reporte)
class ReporteAdmin(admin.ModelAdmin):
    list_display = ("titulo", "usuario", "estado", "creado", "actualizado")
    list_filter = ("estado", "creado")
    search_fields = ("titulo", "descripcion", "usuario__username")
