"""Datos de demostración idempotentes.

Se ejecuta al arrancar el contenedor y también a mano:

    python -m prismapme.infrastructure.db.demo

No crea el esquema: eso lo hace Alembic. Si las tablas no existen, falla con un
mensaje que lo indica.
"""

from __future__ import annotations

import logging
from datetime import date

from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from prismapme.application import auth, rbac
from prismapme.config import get_settings
from prismapme.domain.seguridad.catalogo import RolSistema
from prismapme.infrastructure.db.engine import crear_fabrica_de_sesiones, crear_motor
from prismapme.infrastructure.db.models import (
    AnioEscolar,
    Establecimiento,
    EstadoAnioEscolar,
    Usuario,
)
from prismapme.infrastructure.db.repository import RepositorioBase
from prismapme.infrastructure.db.unit_of_work import Alcance, UnitOfWork

logger = logging.getLogger(__name__)

NOMBRE_ESTABLECIMIENTO = "Liceo de Demostración"
RUT_ESTABLECIMIENTO = "76.543.210-3"
NOMBRE_ANIO = "2026"
CORREO_ADMIN = "director@liceo.cl"
CLAVE_ADMIN = "demo1234"


def sembrar(fabrica: sessionmaker[Session]) -> dict[str, str]:
    """Crea el establecimiento y el año de demostración si no existen."""
    with UnitOfWork(fabrica) as uow:
        sesion = uow.requiere_sesion()

        repositorio = RepositorioBase(Establecimiento, sesion)
        existentes = {
            establecimiento.nombre: establecimiento
            for establecimiento in repositorio.listar()
        }
        establecimiento = existentes.get(NOMBRE_ESTABLECIMIENTO)
        if establecimiento is None:
            establecimiento = repositorio.agregar(
                Establecimiento(nombre=NOMBRE_ESTABLECIMIENTO, rut=RUT_ESTABLECIMIENTO)
            )
            logger.info("establecimiento de demostración creado")

        anios = RepositorioBase(AnioEscolar, sesion, Alcance(establecimiento.id))
        if not any(anio.nombre == NOMBRE_ANIO for anio in anios.listar()):
            anios.agregar(
                AnioEscolar(
                    nombre=NOMBRE_ANIO,
                    estado=EstadoAnioEscolar.ACTIVO,
                    fecha_inicio=date(2026, 3, 1),
                    fecha_fin=date(2026, 12, 31),
                )
            )
            logger.info("año escolar de demostración creado")

        usuarios = RepositorioBase(Usuario, sesion)
        if not usuarios.filtrar(correo=CORREO_ADMIN):
            auth.crear_usuario(
                uow,
                nombre="Director de Demostración",
                correo=CORREO_ADMIN,
                clave=CLAVE_ADMIN,
            )
            logger.info("usuario de demostración creado")

        rbac.sembrar_catalogo(uow)
        administrador = usuarios.filtrar(correo=CORREO_ADMIN)[0]
        rbac.asignar_rol(
            uow,
            usuario_id=administrador.id,
            rol_nombre=RolSistema.SOSTENEDOR.value,
            establecimiento_id=establecimiento.id,
        )

        return {
            "establecimiento_id": establecimiento.id,
            "anio_escolar": NOMBRE_ANIO,
            "correo_admin": CORREO_ADMIN,
        }


def main() -> int:
    ajustes = get_settings()
    motor = crear_motor(ajustes.database_url)
    try:
        resultado = sembrar(crear_fabrica_de_sesiones(motor))
    except OperationalError as error:
        print("No se pudo sembrar: el esquema no existe. Ejecuta antes 'alembic upgrade head'.")
        print(f"Detalle: {error}")
        return 1
    finally:
        motor.dispose()

    print(f"Datos de demostración listos: {resultado['establecimiento_id']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
