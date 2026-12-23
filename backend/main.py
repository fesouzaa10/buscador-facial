from pathlib import Path
from typing import Literal
import threading
import tkinter as tk
from tkinter import filedialog

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from reconhecimento import (
    BASE, get_status, start_search, request_stop, copy_results,
    cleanup_previous_drive_results, _list_drive_images,
    YUNET_MODEL, SFACE_MODEL,
)

app = FastAPI(title="Busca de Fotos por Rosto v9")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class SearchRequest(BaseModel):
    reference_path: str
    folder_path: str = ""
    source_type: Literal["local", "drive"] = "local"
    drive_url: str = ""
    threshold: float = Field(default=0.40, ge=0.28, le=0.60)
    include_candidates: bool = True


class CopyRequest(BaseModel):
    result_ids: list[int] = Field(min_length=1, max_length=10000)
    destination: str = Field(min_length=1, max_length=4096)


class DriveValidationRequest(BaseModel):
    drive_url: str = Field(min_length=1, max_length=2048)


def _dialog(kind: str):
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        if kind == "file":
            result = filedialog.askopenfilename(
                title="Selecione a foto de referência",
                filetypes=[
                    ("Imagens", "*.jpg *.jpeg *.png *.webp *.bmp *.tif *.tiff"),
                    ("Todos os arquivos", "*.*"),
                ],
            )
        else:
            result = filedialog.askdirectory(title="Selecione a pasta de fotos")
    finally:
        root.destroy()
    return result


@app.get("/api/status")
def status():
    return {
        **get_status(),
        "models_ready": YUNET_MODEL.exists() and SFACE_MODEL.exists(),
    }


@app.get("/api/select/{kind}")
def select(kind: str):
    if kind not in {"file", "folder"}:
        raise HTTPException(400, "Tipo inválido.")
    # Tkinter deve rodar fora do contexto da requisição para evitar travamentos.
    result_holder = {"value": ""}

    def run():
        result_holder["value"] = _dialog(kind)

    t = threading.Thread(target=run)
    t.start()
    t.join()

    if not result_holder["value"]:
        raise HTTPException(400, "Seleção cancelada.")
    return {"path": result_holder["value"]}


@app.post("/api/search")
def search(req: SearchRequest):
    try:
        cleanup_previous_drive_results()
        start_search(
            req.reference_path,
            req.folder_path,
            req.threshold,
            req.include_candidates,
            req.source_type,
            req.drive_url,
        )
        return {"ok": True}
    except Exception as e:
        raise HTTPException(400, str(e))



@app.post("/api/drive/validate")
def validate_drive(payload: DriveValidationRequest):
    url = payload.drive_url.strip()
    try:
        images = _list_drive_images(url)
        return {"ok": True, "images": len(images), "message": f"{len(images)} imagem(ns) encontrada(s)."}
    except Exception as e:
        raise HTTPException(400, str(e))

@app.post("/api/stop")
def stop():
    request_stop()
    return {"ok": True}


@app.post("/api/copy")
def copy(req: CopyRequest):
    try:
        return copy_results(req.result_ids, req.destination)
    except Exception as e:
        raise HTTPException(400, str(e))


@app.get("/api/image")
def image(path: str):
    # Só permite servir imagens que pertencem aos resultados da busca atual.
    # Isso impede que a API seja usada para ler arquivos arbitrários do computador.
    try:
        requested = Path(path).expanduser().resolve(strict=True)
    except (OSError, RuntimeError):
        raise HTTPException(404, "Imagem não encontrada.")

    allowed = set()
    for item in get_status().get("results", []):
        raw = item.get("full_path")
        if raw:
            try:
                allowed.add(Path(raw).expanduser().resolve(strict=True))
            except (OSError, RuntimeError):
                continue

    if requested not in allowed or not requested.is_file():
        raise HTTPException(404, "Imagem não encontrada.")
    return FileResponse(requested)


@app.get("/api/health")
def health():
    return {"ok": True, "version": "9.0.0", "drive": True}
