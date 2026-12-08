"""API do Radar Imobiliário."""
import logging
import threading
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from google.api_core.exceptions import GoogleAPIError

from .config import get_settings
from .routers import admin, conta, equipe, ia, imoveis, pagamentos, publico, stats
from .services import bigquery as bq

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
settings = get_settings()

_parar_warmup = threading.Event()


def _loop_warmup() -> None:
    """Aquece o cache no boot e o renova pouco antes do TTL expirar."""
    intervalo = max(60, int(settings.cache_ttl_seconds * 0.9))
    while not _parar_warmup.is_set():
        inicio = time.monotonic()
        bq.aquecer_cache()
        logger.info("Warmup concluído em %.1fs", time.monotonic() - inicio)
        _parar_warmup.wait(intervalo)


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.warmup_habilitado:
        threading.Thread(target=_loop_warmup, daemon=True, name="warmup").start()
    yield
    _parar_warmup.set()


app = FastAPI(
    title="Radar Imobiliário API",
    version="2.0.0",
    description="Inteligência imobiliária sobre BigQuery + Vertex AI.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.exception_handler(GoogleAPIError)
async def bigquery_error_handler(request: Request, exc: GoogleAPIError):
    logging.exception("Erro no Google Cloud: %s", exc)
    return JSONResponse(
        status_code=502,
        content={"detail": "Falha ao consultar o BigQuery. Verifique credenciais e permissões."},
    )


@app.get("/api/health", tags=["health"])
def health():
    return {"status": "ok"}


app.include_router(imoveis.router)
app.include_router(stats.router)
app.include_router(ia.router)
app.include_router(conta.router)
app.include_router(admin.router)
app.include_router(pagamentos.router)
app.include_router(equipe.router)
app.include_router(publico.router)
