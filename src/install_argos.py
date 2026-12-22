"""Install only the data files needed by the local CPU worker."""

from pathlib import Path
import tempfile, hashlib, zipfile
import requests

ROOT = Path(__file__).resolve().parent
MODEL = ROOT / "translate-en_fr-1_9"
URL = "https://argos-net.com/v1/translate-en_fr-1_9.argosmodel"
DIGEST = "3a65ed83364f4e7b06e30f9dd823db1934899ed3ce839e63f46dc7b09dc797b4"
FILES = (
    "model/config.json",
    "model/model.bin",
    "model/shared_vocabulary.json",
    "sentencepiece.model",
    "metadata.json",
    "README.md",
)


def installed():
    return all((MODEL / f).is_file() for f in FILES)


def install():
    with tempfile.TemporaryDirectory(dir=ROOT) as temp:
        archive = Path(temp) / "model.zip"
        digest = hashlib.sha256()
        with requests.get(URL, stream=True, timeout=(10, 90)) as response, archive.open(
            "wb"
        ) as out:
            response.raise_for_status()
            size = int(response.headers.get("Content-Length") or 65000000)
            for chunk in response.iter_content(1024 * 256):
                out.write(chunk)
                digest.update(chunk)
                print("MODEL", min(100, 100 * out.tell() // size), flush=True)
                if out.tell() > 70000000:
                    raise ValueError("Archive inattendue")
        if digest.hexdigest() != DIGEST:
            raise ValueError(
                "Empreinte du modele incorrecte. Installation interrompue."
            )
        with zipfile.ZipFile(archive) as z:
            for f in FILES:
                z.extract(MODEL.name + "/" + f, temp)
        for f in FILES:
            dst = MODEL / f
            dst.parent.mkdir(exist_ok=True, parents=True)
            (Path(temp) / MODEL.name / f).replace(dst)


if __name__ == "__main__":
    import sys

    if not installed() or "--repair" in sys.argv:
        print("Telechargement du modele anglais-francais (65 Mo)...", flush=True)
        install()
    from translation_engines import ArgosEngine

    engine = ArgosEngine()
    try:
        phrase = "Welcome aboard, Admiral!"
        result = engine.translate(phrase)
        if not result.strip() or "▁" in result or phrase == result:
            raise RuntimeError("Test de traduction en echec")
        print("Test local :", result)
    finally:
        engine.close()
