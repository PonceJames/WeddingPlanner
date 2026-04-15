import uuid
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from calculator import build_price_table
from parser import parse_pdf

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

app = FastAPI(title="Wedding Planner – Cost Calculator")

app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
async def root():
    return FileResponse("static/index.html")


@app.post("/upload")
async def upload_pdf(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Solo se aceptan archivos PDF.")

    contents = await file.read()
    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="Archivo demasiado grande (máximo 10 MB).")

    temp_path = UPLOAD_DIR / f"{uuid.uuid4()}.pdf"
    try:
        temp_path.write_bytes(contents)
        raw_items = parse_pdf(str(temp_path))
        price_table = build_price_table(raw_items)
        return {"status": "success", "items": price_table}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Error al procesar el PDF: {exc}")
    finally:
        if temp_path.exists():
            temp_path.unlink()
