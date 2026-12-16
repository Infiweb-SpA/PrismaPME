from pydantic import BaseModel


class LoginForm(BaseModel):
    email: str
    password: str
    establecimiento_id: int
    anio_escolar_id: int
    csrf_token: str


class ContextSwitchForm(BaseModel):
    establecimiento_id: int
    anio_escolar_id: int
    csrf_token: str
