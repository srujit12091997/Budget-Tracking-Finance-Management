from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from app.api.router import api_router
from app.core.config import settings
from app.db.init_db import init_db


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)

web_dir = Path(__file__).resolve().parent / "web"
app.mount("/static", StaticFiles(directory=str(web_dir)), name="static")


@app.get("/", include_in_schema=False)
def web_app() -> HTMLResponse:
    return HTMLResponse(
        """
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <title>Finance Copilot API</title>
    <style>
      body { font-family: Arial, sans-serif; margin: 2rem; line-height: 1.5; color: #1f2937; }
      a { color: #0f766e; font-weight: 600; text-decoration: none; }
      code { background: #f3f4f6; padding: 0.1rem 0.3rem; border-radius: 6px; }
    </style>
  </head>
  <body>
    <h1>Finance Copilot Backend</h1>
    <p>React UI: <a href="http://localhost:5173">http://localhost:5173</a></p>
    <p>API docs: <a href="/docs">/docs</a></p>
    <p>Legacy static UI: <a href="/legacy">/legacy</a></p>
    <p>When running Docker Compose, open <code>http://localhost:5173</code> for the current React interface.</p>
  </body>
</html>
        """
    )


@app.get("/legacy", include_in_schema=False)
def legacy_web_app() -> FileResponse:
    return FileResponse(web_dir / "index.html")
