from __future__ import annotations

import os
import shutil
import tempfile
import threading
import time
from pathlib import Path
from urllib.parse import urlparse

import cv2
import gdown
from gdown.download import _get_session, get_url_from_gdrive_confirmation
import numpy as np

BASE = Path(__file__).resolve().parent
MODELS = BASE / "models"
YUNET_MODEL = MODELS / "face_detection_yunet_2023mar.onnx"
SFACE_MODEL = MODELS / "face_recognition_sface_2021dec.onnx"

IMAGE_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"
}

state = {
    "running": False,
    "stop_requested": False,
    "processed": 0,
    "total": 0,
    "found": 0,
    "errors": 0,
    "message": "Aguardando busca.",
    "results": [],
    "started_at": None,
    "source": "local",
    "failed_files": [],
    "download_retries": 0,
}

_lock = threading.Lock()


class FaceEngine:
    def __init__(self, detect_threshold: float = 0.80):
        if not YUNET_MODEL.exists() or not SFACE_MODEL.exists():
            raise FileNotFoundError(
                "Modelos não encontrados. Execute 'python baixar_modelos.py' "
                "na pasta backend."
            )

        self.detector = cv2.FaceDetectorYN.create(
            str(YUNET_MODEL), "", (320, 320),
            detect_threshold, 0.3, 5000,
            cv2.dnn.DNN_BACKEND_OPENCV,
            cv2.dnn.DNN_TARGET_CPU,
        )
        self.recognizer = cv2.FaceRecognizerSF.create(
            str(SFACE_MODEL), "",
            cv2.dnn.DNN_BACKEND_OPENCV,
            cv2.dnn.DNN_TARGET_CPU,
        )

    def detect(self, image: np.ndarray):
        if image is None or image.size == 0:
            return []
        h, w = image.shape[:2]
        self.detector.setInputSize((w, h))
        _, faces = self.detector.detect(image)
        if faces is None:
            return []
        return [face for face in faces]

    def feature(self, image: np.ndarray, face):
        aligned = self.recognizer.alignCrop(image, face)
        return self.recognizer.feature(aligned)

    def compare(self, ref_image, ref_face, image, face):
        ref_feature = self.feature(ref_image, ref_face)
        query_feature = self.feature(image, face)
        score = float(self.recognizer.match(
            ref_feature, query_feature, cv2.FaceRecognizerSF_FR_COSINE
        ))
        return score


def _list_images(folder: Path):
    for root, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if d not in {
            ".venv", "node_modules", ".git", "__pycache__"
        }]
        for name in files:
            p = Path(root) / name
            if p.suffix.lower() in IMAGE_EXTENSIONS:
                yield p


def _read_image(path: Path):
    # imdecode suporta caminhos Unicode no Windows melhor que imread em alguns cenários.
    try:
        data = np.fromfile(str(path), dtype=np.uint8)
        if data.size == 0:
            return None
        return cv2.imdecode(data, cv2.IMREAD_COLOR)
    except Exception:
        return None


def _resize_for_detection(image, max_dim=1800):
    h, w = image.shape[:2]
    m = max(h, w)
    if m <= max_dim:
        return image
    scale = max_dim / m
    return cv2.resize(image, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)


def _set_message(message):
    with _lock:
        state["message"] = message


DRIVE_IMAGE_EXTENSIONS = IMAGE_EXTENSIONS

def _reset(total, source="local"):
    with _lock:
        state.update({
            "running": True,
            "stop_requested": False,
            "processed": 0,
            "total": total,
            "found": 0,
            "errors": 0,
            "message": "Iniciando...",
            "results": [],
            "started_at": time.time(),
            "source": source,
            "failed_files": [],
            "download_retries": 0,
        })


def _finish(message="Busca concluída."):
    with _lock:
        state["running"] = False
        state["message"] = message


def request_stop():
    with _lock:
        state["stop_requested"] = True
        state["message"] = "Parando..."


def get_status():
    with _lock:
        s = dict(state)
        s["results"] = list(state["results"])
        return s


def _list_drive_images(url: str):
    """Lista os arquivos de uma pasta pública do Drive sem baixar seus conteúdos."""
    url = (url or "").strip()
    parsed = urlparse(url)
    valid_host = (parsed.hostname or "").lower() == "drive.google.com"
    valid_path = (
        parsed.path.startswith("/drive/folders/")
        or (parsed.path.startswith("/drive/u/") and "/folders/" in parsed.path)
    )
    if parsed.scheme != "https" or not valid_host or not valid_path:
        raise ValueError("Cole um link HTTPS de pasta do Google Drive válido.")

    try:
        entries = gdown.download_folder(
            url=url,
            quiet=True,
            use_cookies=False,
            skip_download=True,
        )
    except Exception as e:
        raise RuntimeError(
            "Não foi possível acessar a pasta do Google Drive. "
            "Verifique se ela está como 'Qualquer pessoa com o link' e tente novamente. "
            f"Detalhes: {e}"
        ) from e

    images = []
    for entry in entries or []:
        name = str(getattr(entry, "path", "") or "")
        file_id = str(getattr(entry, "id", "") or "")
        if not file_id or not name:
            continue
        if Path(name).suffix.lower() not in DRIVE_IMAGE_EXTENSIONS:
            continue
        images.append({"id": file_id, "path": name})

    return images


def start_search(reference_path: str, folder_path: str = "",
                 threshold: float = 0.40,
                 include_candidates: bool = True,
                 source_type: str = "local",
                 drive_url: str = ""):
    with _lock:
        if state["running"]:
            raise RuntimeError("Já existe uma busca em andamento.")

    reference = Path(reference_path).expanduser().resolve()
    if not reference.is_file():
        raise FileNotFoundError("A foto de referência não foi encontrada.")

    if source_type == "drive":
        drive_images = _list_drive_images(drive_url)
        if not drive_images:
            raise RuntimeError("Nenhuma imagem foi encontrada na pasta do Google Drive.")
        _reset(len(drive_images), "drive")
        thread = threading.Thread(
            target=_search_drive_worker,
            args=(reference, drive_images, float(threshold), bool(include_candidates)),
            daemon=True,
        )
        thread.start()
        return

    folder = Path(folder_path).expanduser().resolve()
    if not folder.is_dir():
        raise FileNotFoundError("A pasta de fotos não foi encontrada.")

    images = list(_list_images(folder))
    if not images:
        raise RuntimeError("Nenhuma imagem foi encontrada na pasta selecionada.")

    _reset(len(images), "local")
    thread = threading.Thread(
        target=_search_worker,
        args=(reference, folder, images, float(threshold), bool(include_candidates)),
        daemon=True,
    )
    thread.start()


def _prepare_reference(engine, reference):
    ref_img = _read_image(reference)
    if ref_img is None:
        raise RuntimeError("Não foi possível abrir a foto de referência.")
    ref_img = _resize_for_detection(ref_img)
    ref_faces = engine.detect(ref_img)
    if not ref_faces:
        raise RuntimeError("Nenhum rosto foi encontrado na foto de referência.")
    ref_face = max(ref_faces, key=lambda f: float(f[2] * f[3]))
    ref_feature = engine.feature(ref_img, ref_face)
    return ref_img, ref_feature


def _score_image(engine, ref_feature, img):
    img_small = _resize_for_detection(img)
    faces = engine.detect(img_small)
    best_score = -1.0
    for face in faces:
        try:
            aligned = engine.recognizer.alignCrop(img_small, face)
            feature = engine.recognizer.feature(aligned)
            score = float(engine.recognizer.match(
                ref_feature, feature, cv2.FaceRecognizerSF_FR_COSINE
            ))
            if score > best_score:
                best_score = score
        except Exception:
            continue
    return img_small, faces, best_score


def _search_worker(reference, folder, images, threshold, include_candidates):
    try:
        _set_message("Carregando modelos YuNet + SFace...")
        engine = FaceEngine()
        _, ref_feature = _prepare_reference(engine, reference)

        candidate_threshold = max(0.28, min(0.55, threshold - 0.04))

        for idx, path in enumerate(images, start=1):
            with _lock:
                if state["stop_requested"]:
                    _finish("Busca interrompida.")
                    return
            _set_message(f"Analisando: {path.name}")
            img = _read_image(path)
            if img is None:
                with _lock:
                    state["errors"] += 1
                    state["processed"] = idx
                continue

            img_small, faces, best_score = _score_image(engine, ref_feature, img)
            relative = str(path.relative_to(folder))
            item = {
                "id": idx,
                "name": path.name,
                "relative_path": relative,
                "full_path": str(path),
                "score": round(best_score, 4) if best_score >= 0 else 0,
                "matched": bool(best_score >= threshold),
                "candidate": bool(include_candidates and best_score >= candidate_threshold),
                "face_count": len(faces),
                "source": "local",
            }
            if item["matched"]:
                with _lock:
                    state["found"] += 1
                    state["results"].append(item)
            elif item["candidate"]:
                with _lock:
                    state["results"].append(item)
            with _lock:
                state["processed"] = idx
        _finish("Busca concluída.")
    except Exception as e:
        with _lock:
            state["errors"] += 1
        _finish(f"Erro: {e}")


def _drive_session():
    """Cria uma única sessão HTTP para toda a busca no Drive.

    A V8 criava uma nova sessão do gdown para cada foto. Em pastas grandes,
    isso pode aumentar bastante a chance de o Google Drive responder com
    bloqueios temporários/limitação de requisições. A V9 mantém uma sessão,
    faz tentativas com espera progressiva e usa o mecanismo de confirmação
    do próprio gdown para arquivos que exigem confirmação de download.
    """
    user_agent = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/139.0.0.0 Safari/537.36"
    )
    session, _ = _get_session(
        proxy=None,
        use_cookies=True,
        user_agent=user_agent,
    )
    session.headers.update({
        "Accept": "*/*",
        "Connection": "keep-alive",
    })
    return session


def _download_drive_file(session, file_id: str, output: Path, retries: int = 4):
    """Baixa uma foto pública do Drive com retries e backoff.

    Retorna a Path do arquivo quando o download foi concluído.
    Levanta uma exceção somente depois de esgotar as tentativas.
    """
    output.parent.mkdir(parents=True, exist_ok=True)
    url = f"https://drive.google.com/uc?id={file_id}"
    last_error = None

    for attempt in range(retries):
        response = None
        try:
            response = session.get(
                url,
                stream=True,
                timeout=(20, 90),
                allow_redirects=True,
            )

            # Respostas transitórias do Google: espere e tente novamente.
            if response.status_code in {408, 429, 500, 502, 503, 504}:
                raise RuntimeError(
                    f"Google Drive respondeu HTTP {response.status_code}"
                )

            response.raise_for_status()

            content_type = response.headers.get("Content-Type", "")

            # O Drive pode devolver uma página HTML de confirmação antes
            # do arquivo real. Reutilizamos o parser do gdown.
            if content_type.lower().startswith("text/html"):
                html = response.text
                response.close()
                response = None
                url = get_url_from_gdrive_confirmation(html)
                response = session.get(
                    url,
                    stream=True,
                    timeout=(20, 90),
                    allow_redirects=True,
                )
                response.raise_for_status()
                content_type = response.headers.get("Content-Type", "")
                if content_type.lower().startswith("text/html"):
                    raise RuntimeError(
                        "Google Drive retornou uma página HTML em vez da imagem"
                    )

            tmp = output.with_suffix(output.suffix + ".part")
            tmp.unlink(missing_ok=True)

            with tmp.open("wb") as fh:
                total = 0
                for chunk in response.iter_content(chunk_size=1024 * 1024):
                    if chunk:
                        fh.write(chunk)
                        total += len(chunk)

            response.close()
            response = None

            if total <= 0:
                raise RuntimeError("download vazio")

            # Uma imagem deve ser decodificável depois; a validação de
            # conteúdo é feita pelo _read_image antes de entrar nos resultados.
            os.replace(tmp, output)
            return output

        except Exception as exc:
            last_error = exc
            try:
                if response is not None:
                    response.close()
            except Exception:
                pass
            try:
                output.with_suffix(output.suffix + ".part").unlink(missing_ok=True)
            except Exception:
                pass

            if attempt < retries - 1:
                wait = min(12.0, 1.5 * (2 ** attempt))
                with _lock:
                    state["download_retries"] += 1
                _set_message(
                    f"Tentativa {attempt + 2}/{retries}: "
                    f"aguardando para baixar novamente..."
                )
                time.sleep(wait)

    raise RuntimeError(str(last_error) if last_error else "falha no download")


def _search_drive_worker(reference, entries, threshold, include_candidates):
    temp_root = Path(tempfile.mkdtemp(prefix="buscar_fotos_drive_v9_"))
    session = None
    try:
        _set_message("Carregando modelos YuNet + SFace...")
        engine = FaceEngine()
        _, ref_feature = _prepare_reference(engine, reference)
        candidate_threshold = max(0.28, min(0.55, threshold - 0.04))
        session = _drive_session()

        for idx, entry in enumerate(entries, start=1):
            with _lock:
                if state["stop_requested"]:
                    _finish("Busca interrompida.")
                    return

            drive_path = Path(entry["path"])
            _set_message(f"Baixando/analisando: {drive_path.name}")
            local_file = temp_root / drive_path
            local_file.parent.mkdir(parents=True, exist_ok=True)

            try:
                _download_drive_file(
                    session,
                    entry["id"],
                    local_file,
                    retries=4,
                )

                img = _read_image(local_file)
                if img is None:
                    raise RuntimeError("arquivo baixado não é uma imagem válida")

                _, faces, best_score = _score_image(engine, ref_feature, img)
                matched = bool(best_score >= threshold)
                candidate = bool(
                    include_candidates and best_score >= candidate_threshold
                )

                item = {
                    "id": idx,
                    "name": drive_path.name,
                    "relative_path": str(drive_path),
                    "full_path": str(local_file),
                    "score": round(best_score, 4) if best_score >= 0 else 0,
                    "matched": matched,
                    "candidate": candidate,
                    "face_count": len(faces),
                    "source": "drive",
                    "drive_file_id": entry["id"],
                }

                if matched or candidate:
                    with _lock:
                        if matched:
                            state["found"] += 1
                        state["results"].append(item)
                else:
                    local_file.unlink(missing_ok=True)

            except Exception as exc:
                with _lock:
                    state["errors"] += 1
                    state["failed_files"].append({
                        "name": drive_path.name,
                        "path": str(drive_path),
                        "error": str(exc)[:300],
                    })
                local_file.unlink(missing_ok=True)
                local_file.with_suffix(local_file.suffix + ".part").unlink(missing_ok=True)

            with _lock:
                state["processed"] = idx

            # Pequena pausa para reduzir a chance de o Drive limitar uma
            # sequência muito rápida de downloads.
            time.sleep(0.15)

        _finish("Busca concluída.")
    except Exception as e:
        with _lock:
            state["errors"] += 1
            state["failed_files"].append({
                "name": "Busca inteira",
                "path": "",
                "error": str(e)[:300],
            })
        _finish(f"Erro: {e}")
    finally:
        if session is not None:
            try:
                session.close()
            except Exception:
                pass
        # Os arquivos que viraram resultados permanecem para visualização
        # e cópia. Os demais já foram apagados durante o processamento.

def cleanup_previous_drive_results():
    with _lock:
        old = [x.get("full_path") for x in state["results"] if x.get("source") == "drive"]
    for raw in old:
        if not raw:
            continue
        try:
            p = Path(raw)
            if p.is_file() and "buscar_fotos_drive_" in str(p.parent):
                p.unlink(missing_ok=True)
                parent = p.parent
                while parent.name.startswith("buscar_fotos_drive_") and parent != parent.parent:
                    try:
                        parent.rmdir()
                    except OSError:
                        break
                    parent = parent.parent
        except Exception:
            pass



def copy_results(result_ids: list[int], destination: str):
    dest = Path(destination).expanduser().resolve()
    dest.mkdir(parents=True, exist_ok=True)

    with _lock:
        items = list(state["results"])

    selected_ids = set(result_ids)
    selected = [x for x in items if x["id"] in selected_ids]

    copied = 0

    for item in selected:
        source = Path(item["full_path"]).resolve()

        if not source.is_file():
            continue

        relative = Path(item["relative_path"])

        # Impede caminhos absolutos e tentativas de sair da pasta.
        if relative.is_absolute() or ".." in relative.parts:
            continue

        target = (dest / relative).resolve()

        # Confirma que o destino continua dentro da pasta escolhida.
        if not target.is_relative_to(dest):
            continue

        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        copied += 1

    return {"copied": copied, "destination": str(dest)}
