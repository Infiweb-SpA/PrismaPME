"""Dependencias reutilizables de los routers."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session, sessionmaker

from prismapme.infrastructure.db.unit_of_work import UnitOfWork


def obtener_fabrica(request: Request) -> sessionmaker[Session]:
    return request.app.state.fabrica_sesiones


def obtener_uow(request: Request) -> Iterator[UnitOfWork]:
    """Una transacción por petición: commit al responder, rollback si hay error."""
    with UnitOfWork(obtener_fabrica(request)) as uow:
        yield uow


UowDep = Annotated[UnitOfWork, Depends(obtener_uow)]
