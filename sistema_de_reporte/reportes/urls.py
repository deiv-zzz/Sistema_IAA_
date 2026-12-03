from django.contrib.auth import views as auth_views
from django.urls import path
from . import views

urlpatterns = [
    path("", views.index, name="index"),

    # Autenticación
    path("login/", auth_views.LoginView.as_view(template_name="reportes/login.html", redirect_authenticated_user=True), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("panel/", views.panel, name="panel"),

    # Alumno (el tutor reutiliza estas mismas vistas con ?alumno=<id>)
    path("alumno/", views.panel_alumno, name="panel_alumno"),
    path("alumno/reportes/", views.ver_reportes, name="ver_reportes"),
    path("alumno/faltas/", views.ver_faltas, name="ver_faltas"),
    path("reportes/<int:pk>/", views.detalle_reporte, name="detalle_reporte"),

    # Maestro
    path("maestro/", views.panel_maestro, name="panel_maestro"),
    path("historial/", views.historial, name="historial"),
    path("reportes/nuevo/", views.crear_reporte, name="crear_reporte"),
    path("reportes/<int:pk>/editar/", views.modificar_reporte, name="modificar_reporte"),
    path("reportes/<int:pk>/eliminar/", views.eliminar_reporte, name="eliminar_reporte"),
    path("lista/", views.lista_grupos, name="lista_grupos"),
    path("lista/<int:grupo_id>/", views.pasar_lista, name="pasar_lista"),

    # Administrador
    path("administrador/", views.panel_admin, name="panel_admin"),
    path("administrador/cuentas/", views.cuentas, name="cuentas"),
    path("administrador/cuentas/nueva/", views.crear_cuenta, name="crear_cuenta"),
    path("administrador/grupos/", views.grupos, name="grupos"),
    path("administrador/grupos/nuevo/", views.crear_grupo, name="crear_grupo"),
]
