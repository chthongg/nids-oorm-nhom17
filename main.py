from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import router as api_router


PROJECT_ROOT = Path(__file__).resolve().parent

app = FastAPI(title="NIDS Baseline Dashboard")
app.include_router(api_router)
app.mount("/dashboard", StaticFiles(directory=PROJECT_ROOT / "app" / "static" / "dashboard"), name="dashboard")
app.mount("/vendor", StaticFiles(directory=PROJECT_ROOT / "app" / "static" / "vendor"), name="vendor")


@app.get("/", include_in_schema=False)
async def root():
    return RedirectResponse(url="/dashboard/index.html")


@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    return FileResponse(PROJECT_ROOT / "app" / "static" / "dashboard" / "favicon.svg", media_type="image/svg+xml")
