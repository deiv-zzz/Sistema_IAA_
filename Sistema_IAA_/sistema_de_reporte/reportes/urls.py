from django.urls import path
from . import views

urlpatterns = [
    path('profesor/', views.registrar_profesor, name='registrar_profesor'),
    path('materia/', views.registrar_materia, name='registrar_materia'),
    path('alumno/', views.registrar_alumno, name='registrar_alumno'),
    path('reporte/', views.crear_reporte, name='crear_reporte'),
]