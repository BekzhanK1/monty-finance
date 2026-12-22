from contextlib import asynccontextmanager

from app.finance.routers import (
    analytics,
    auth,
    budgets,
    categories,
    digest,
    goals,
    hidden_transactions,
    integrations,
    settings,
    statements,
    telegram,
    transactions,
    voice,
)
from app.core.errors import DomainError
from app.mcp_server import router as claude_connector
from app.mcp_server.server import mcp
from app.core.migrations import run_migrations
from app.finance.services.scheduler import scheduler, setup_scheduler
from app.finance.services.telegram_statements import register_webhook
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse


@asynccontextmanager
async def lifespan(app: FastAPI):
    run_migrations()

    setup_scheduler()
    scheduler.start()
    await register_webhook()

    async with mcp.session_manager.run():
        yield

    scheduler.shutdown()


app = FastAPI(
    title="Monty API",
    version="1.0.0",
    description="Financial tracker API for couple",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(categories.router)
app.include_router(transactions.router)
app.include_router(hidden_transactions.router)
app.include_router(budgets.router)
app.include_router(goals.router)
app.include_router(digest.router)
app.include_router(settings.router)
app.include_router(analytics.router)
app.include_router(integrations.router)
app.include_router(voice.router)
app.include_router(statements.router)
app.include_router(telegram.router)
app.include_router(claude_connector.router)


@app.exception_handler(DomainError)
def domain_error_handler(_request: Request, exc: DomainError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})


@app.get("/")
def root():
    return {"status": "ok", "message": "Monty API is running"}


@app.get("/health")
def health():
    return {"status": "healthy"}


# The MCP server and its OAuth endpoints (/mcp, /mcp/login, /authorize, /token, /register, /.well-known/…).
# Mounted last at the root: every route above matches first.
app.mount("/", mcp.streamable_http_app())
