import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse

from app.core.config import API_VERSION, CORS_ORIGINS, FRONTEND_DIST
from app.api.routes import router
from app.services.collection import NotReadyError, store
from app.services.query_service import InvalidPatternError
from app.services.search_service import NotFoundError

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def lifespan(_: FastAPI):
    store.start()
    yield


app = FastAPI(
    title="Sift API",
    description="Search over the inverted index, with the evidence behind every result",
    version=API_VERSION,
    lifespan=lifespan,
)

app.add_middleware(GZipMiddleware, minimum_size=1024)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.exception_handler(NotFoundError)
async def not_found(_: Request, error: NotFoundError):
    return JSONResponse(status_code=404, content={"detail": str(error)})


@app.exception_handler(InvalidPatternError)
async def invalid_pattern(_: Request, error: InvalidPatternError):
    return JSONResponse(status_code=400, content={"detail": str(error)})


@app.exception_handler(NotReadyError)
async def not_ready(_: Request, error: NotReadyError):
    return JSONResponse(status_code=503, content={"detail": str(error)})


app.include_router(router)


@app.get("/{path:path}", include_in_schema=False)
def frontend(path: str):
    """Serve the built interface, so one command runs the whole project."""
    root = FRONTEND_DIST.resolve()
    if path == "api" or path.startswith("api/"):
        raise HTTPException(status_code=404, detail="Unknown API address.")
    if not (root / "index.html").is_file():
        return JSONResponse({"message": "The interface is not built yet. Run: cd frontend; npm install; npm run build"})
    file = (root / path).resolve()
    if path and file.is_file() and file.is_relative_to(root):
        # s-maxage lets a hosting CDN (Vercel's) keep the hashed assets too, so they don't reach the server again.
        cached = "public, max-age=31536000, s-maxage=31536000, immutable" if path.startswith("assets/") else "no-cache"
        return FileResponse(file, headers={"Cache-Control": cached})
    if path.startswith("assets/"):
        raise HTTPException(status_code=404)
    return FileResponse(root / "index.html", headers={"Cache-Control": "no-cache"})
