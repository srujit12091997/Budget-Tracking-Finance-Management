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
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI Expense Intelligence Copilot — API</title>
    <style>
      :root { color-scheme: light dark; }
      * { box-sizing: border-box; }
      body {
        margin: 0;
        min-height: 100vh;
        display: grid;
        place-items: center;
        font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
        color: #0f172a;
        background:
          radial-gradient(circle at top right, rgba(15, 76, 129, 0.18), transparent 45%),
          radial-gradient(circle at bottom left, rgba(15, 118, 110, 0.16), transparent 40%),
          #f5f7fb;
      }
      .card {
        background: #ffffff;
        border: 1px solid #dbe4ef;
        border-radius: 18px;
        padding: 2.4rem 2.6rem;
        max-width: 460px;
        box-shadow: 0 18px 50px rgba(15, 23, 42, 0.1);
      }
      .mark {
        width: 52px; height: 52px; border-radius: 14px;
        background: linear-gradient(140deg, #0f4c81, #0f766e);
        display: grid; place-items: center; color: #fff; font-weight: 700;
        margin-bottom: 1.1rem;
      }
      h1 { font-size: 1.4rem; margin: 0 0 0.3rem; letter-spacing: -0.02em; }
      p.lead { color: #64748b; margin: 0 0 1.4rem; line-height: 1.5; }
      a.row {
        display: flex; align-items: center; justify-content: space-between;
        text-decoration: none; color: #0f172a; font-weight: 600;
        border: 1px solid #dbe4ef; border-radius: 12px;
        padding: 0.8rem 1rem; margin-bottom: 0.6rem;
        transition: border-color 120ms ease, transform 120ms ease;
      }
      a.row:hover { border-color: #0f4c81; transform: translateY(-1px); }
      a.row span.tag { color: #0f766e; font-size: 0.85rem; }
    </style>
  </head>
  <body>
    <div class="card">
      <div class="mark">AI</div>
      <h1>Expense Intelligence Copilot</h1>
      <p class="lead">Backend is running. Open the app or explore the API.</p>
      <a class="row" href="http://localhost:5173">React App <span class="tag">:5173 &rarr;</span></a>
      <a class="row" href="/docs">Interactive API Docs <span class="tag">/docs &rarr;</span></a>
      <a class="row" href="/legacy">Legacy Static UI <span class="tag">/legacy &rarr;</span></a>
    </div>
  </body>
</html>
        """
    )


@app.get("/legacy", include_in_schema=False)
def legacy_web_app() -> FileResponse:
    return FileResponse(web_dir / "index.html")
