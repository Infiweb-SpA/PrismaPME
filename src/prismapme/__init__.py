"""PrismaPME — ERP de gestión PME y acompañamiento escolar.

Organización por capas (Clean Architecture pragmática):

- ``domain``         entidades, reglas de negocio y contratos.
- ``application``    casos de uso y orquestación.
- ``infrastructure`` adaptadores técnicos (persistencia, archivos, parsers).
- ``interfaces``     entrada HTTP (FastAPI): routers, esquemas y middleware.
"""

__version__ = "0.1.0"
