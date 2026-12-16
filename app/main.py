from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

from app.core.config import get_settings
from app.core.rbac import sidebar_context
from app.core.session import enforce_idle_timeout
from app.routers import admin_rbac, auth, dia, evaluar, nomina, planes_locales, talleres

settings = get_settings()

app = FastAPI(title=settings.app_name, debug=settings.debug)

_SESSION_EXEMPT_PREFIXES = ("/static/", "/login", "/logout", "/health")


@app.middleware("http")
async def session_inactivity_middleware(request: Request, call_next):
    """Controla el vencimiento de sesion por inactividad.

    Se registra antes de SessionMiddleware para que esta sea la mas externa y
    la sesion ya este disponible en request.session al ejecutarse este middleware.
    """
    path = request.url.path
    if not path.startswith(_SESSION_EXEMPT_PREFIXES) and enforce_idle_timeout(request):
        if path.startswith("/api"):
            return JSONResponse(status_code=401, content={"detail": "Sesión expirada por inactividad"})
        return RedirectResponse(url="/login?expirada=1", status_code=303)
    return await call_next(request)


app.add_middleware(
    SessionMiddleware,
    secret_key=settings.secret_key,
    session_cookie=settings.session_cookie_name,
    max_age=settings.session_max_age,
    https_only=False,
    same_site="lax",
)

app.mount("/static", StaticFiles(directory="app/static"), name="static")

templates = Jinja2Templates(directory="app/templates", context_processors=[sidebar_context])
app.state.templates = templates


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    if exc.status_code == 401 and "text/html" in request.headers.get("accept", ""):
        return RedirectResponse(url="/login", status_code=303)
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


@app.get("/health")
def health():
    return {"status": "ok"}


app.include_router(auth.router)
app.include_router(admin_rbac.router)
app.include_router(nomina.router)
app.include_router(evaluar.router)
app.include_router(dia.router)
app.include_router(planes_locales.router)
app.include_router(talleres.router)
