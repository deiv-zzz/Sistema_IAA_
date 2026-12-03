from django.contrib import admin
from .models import Asistencia, Comentario, Grupo, Perfil, Reporte

@admin.register(Reporte)
class ReporteAdmin(admin.ModelAdmin):
    list_display = ("titulo", "alumno", "tipo", "usuario", "estado", "creado", "actualizado")
    list_filter = ("tipo", "estado", "creado")
    search_fields = ("titulo", "descripcion", "usuario__username", "alumno__username")

@admin.register(Perfil)
class PerfilAdmin(admin.ModelAdmin):
    list_display = ("usuario", "rol", "grupo", "tutor")
    list_filter = ("rol", "grupo")
    search_fields = ("usuario__username",)

@admin.register(Grupo)
class GrupoAdmin(admin.ModelAdmin):
    list_display = ("nombre",)
    filter_horizontal = ("maestros",)

@admin.register(Asistencia)
class AsistenciaAdmin(admin.ModelAdmin):
    list_display = ("alumno", "grupo", "fecha", "presente", "registrado_por")
    list_filter = ("presente", "grupo", "fecha")

@admin.register(Comentario)
class ComentarioAdmin(admin.ModelAdmin):
    list_display = ("reporte", "autor", "creado")
