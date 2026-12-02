from django.contrib.auth import views as auth_views
from django.urls import path
from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("registro/", views.registro, name="registro"),
    path("login/", auth_views.LoginView.as_view(template_name="reportes/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("historial/", views.historial, name="historial"),
    path("reportes/nuevo/", views.crear_reporte, name="crear_reporte"),
    path("reportes/<int:pk>/editar/", views.modificar_reporte, name="modificar_reporte"),
    path("reportes/<int:pk>/eliminar/", views.eliminar_reporte, name="eliminar_reporte"),
]
