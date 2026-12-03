from django.conf import settings
from django.db import models


class Grupo(models.Model):
    """Grupo escolar. Un grupo tiene varios alumnos y puede ser atendido por varios maestros."""
    nombre = models.CharField(max_length=60, unique=True)
    maestros = models.ManyToManyField(
        settings.AUTH_USER_MODEL, blank=True, related_name="grupos_asignados"
    )

    class Meta:
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class Perfil(models.Model):
    """Rol de cada cuenta. Los datos de acceso siguen viviendo en el User de Django."""
    ALUMNO = "alumno"
    MAESTRO = "maestro"
    TUTOR = "tutor"
    ADMINISTRADOR = "administrador"
    ROLES = [
        (ALUMNO, "Alumno"),
        (MAESTRO, "Maestro"),
        (TUTOR, "Tutor"),
        (ADMINISTRADOR, "Administrador"),
    ]

    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="perfil"
    )
    rol = models.CharField(max_length=20, choices=ROLES, default=ALUMNO)
    # Solo para alumnos:
    grupo = models.ForeignKey(
        Grupo, on_delete=models.SET_NULL, null=True, blank=True, related_name="alumnos"
    )
    tutor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="perfiles_tutorados",
    )

    def __str__(self):
        return f"{self.usuario.get_username()} ({self.get_rol_display()})"


class Reporte(models.Model):
    ESTADOS = [
        ("pendiente", "Pendiente"),
        ("en_proceso", "En proceso"),
        ("resuelto", "Resuelto"),
    ]
    TIPOS = [
        ("actitudinal", "Actitudinal"),
        ("academico", "Académico"),
    ]
    # Quien crea el reporte (el maestro).
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reportes")
    # Alumno al que se refiere el reporte.
    alumno = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="reportes_recibidos",
    )
    tipo = models.CharField(max_length=20, choices=TIPOS, default="actitudinal")
    titulo = models.CharField(max_length=150)
    descripcion = models.TextField()
    estado = models.CharField(max_length=20, choices=ESTADOS, default="pendiente")
    creado = models.DateTimeField(auto_now_add=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-creado"]

    def __str__(self):
        return self.titulo


class Comentario(models.Model):
    reporte = models.ForeignKey(Reporte, on_delete=models.CASCADE, related_name="comentarios")
    autor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="comentarios")
    texto = models.TextField()
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["creado"]

    def __str__(self):
        return f"Comentario de {self.autor} en {self.reporte}"


class Asistencia(models.Model):
    """Registro de lista: una fila por alumno, grupo y fecha. presente=False es una falta."""
    alumno = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="asistencias")
    grupo = models.ForeignKey(Grupo, on_delete=models.CASCADE, related_name="asistencias")
    fecha = models.DateField()
    presente = models.BooleanField(default=True)
    registrado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="listas_pasadas",
    )

    class Meta:
        ordering = ["-fecha", "alumno__username"]
        constraints = [
            models.UniqueConstraint(fields=["alumno", "grupo", "fecha"], name="asistencia_unica_por_dia")
        ]

    def __str__(self):
        return f"{self.alumno} - {self.fecha} - {'presente' if self.presente else 'falta'}"
