from pathlib import Path
from urllib.request import Request, urlopen
import hashlib
import sys

BASE = Path(__file__).resolve().parent
MODELS = BASE / "models"
MODELS.mkdir(parents=True, exist_ok=True)

ARQUIVOS = {
    "face_detection_yunet_2023mar.onnx": {
        "url": "https://huggingface.co/opencv/face_detection_yunet/resolve/main/face_detection_yunet_2023mar.onnx",
        "sha256": "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4",
    },
    "face_recognition_sface_2021dec.onnx": {
        "url": "https://huggingface.co/opencv/face_recognition_sface/resolve/main/face_recognition_sface_2021dec.onnx",
        "sha256": "0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79",
    },
}

def sha256(path: Path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def baixar(nome, info):
    destino = MODELS / nome
    if destino.exists():
        atual = sha256(destino)
        if atual.lower() == info["sha256"].lower():
            print(f"[OK] {nome} já está correto.")
            return
        print(f"[AVISO] {nome} existe, mas a assinatura não confere. Baixando novamente...")

    tmp = destino.with_suffix(destino.suffix + ".download")
    print(f"[DOWNLOAD] {nome}")
    req = Request(info["url"], headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(req, timeout=120) as response, tmp.open("wb") as out:
        total = response.headers.get("Content-Length")
        total = int(total) if total else None
        recebido = 0
        while True:
            bloco = response.read(1024 * 1024)
            if not bloco:
                break
            out.write(bloco)
            recebido += len(bloco)
            if total:
                pct = recebido * 100 // total
                print(f"\r        {pct:3d}% ({recebido/1024/1024:.1f} MB)", end="", flush=True)
    print()
    if sha256(tmp).lower() != info["sha256"].lower():
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f"SHA256 inválido para {nome}.")
    tmp.replace(destino)
    print(f"[OK] {nome}")

def main():
    print("=" * 60)
    print("Modelos YuNet + SFace")
    print("=" * 60)
    try:
        for nome, info in ARQUIVOS.items():
            baixar(nome, info)
    except Exception as e:
        print("\nERRO ao baixar os modelos:")
        print(e)
        print("\nVerifique sua conexão com a internet e tente novamente.")
        sys.exit(1)
    print("\nModelos prontos.")

if __name__ == "__main__":
    main()
