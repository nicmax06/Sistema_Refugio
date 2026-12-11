"""Roles y permisos.
En la base de datos los roles son ADMINISTRADOR y ENCARGADO; en pantalla el ENCARGADO se muestra como TRABAJADOR.
Los permisos se controlan en la interfaz Y en las funciones (nunca solo en la pantalla)."""
from Funciones.utilidades import ErrorNegocio

ROL_ADMINISTRADOR = "ADMINISTRADOR"
ROL_ENCARGADO = "ENCARGADO"
NOMBRES_ROL = {
    ROL_ADMINISTRADOR: ROL_ADMINISTRADOR,
    ROL_ENCARGADO: "TRABAJADOR",
}
MODULOS_SOLO_ADMIN = ("Reportes", "Usuarios")  # Módulos que solo abre el administrador


def nombre_rol(rol):
    """Nombre que se muestra en pantalla para un rol de la base."""
    return NOMBRES_ROL.get(rol, rol)


def rol_desde_nombre(texto):
    """'TRABAJADOR' (pantalla) -> 'ENCARGADO' (base). Acepta tambien el valor de la base."""
    texto = (texto or "").strip().upper()
    for rol_bd, nombre_visible in NOMBRES_ROL.items():
        if texto in (rol_bd, nombre_visible):
            return rol_bd
    return None


def es_admin(usuario):
    return bool(usuario) and usuario.get("rol") == ROL_ADMINISTRADOR


def exigir_sesion(usuario):
    if not usuario:
        raise ErrorNegocio("Debe iniciar sesión para realizar esta operación.")


def exigir_admin(usuario, accion="realizar esta operación"):
    exigir_sesion(usuario)
    if not es_admin(usuario):
        raise ErrorNegocio(f"Solo el administrador puede {accion}.")
