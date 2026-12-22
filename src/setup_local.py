"""Install the pinned purelib/platlib wheels next to CPython. No system changes."""

import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent
RUNTIME = ROOT / "python"
PACKAGES = RUNTIME / "engine"
MANIFEST = ROOT / "engine.json"
STAMP = PACKAGES / ".installed"


def digest():
    return hashlib.sha256(MANIFEST.read_bytes()).hexdigest()


def download(url, dest, expected):
    if not url.startswith("https://files.pythonhosted.org/packages/"):
        raise ValueError("URL de paquet inconnue")
    for attempt in range(3):
        try:
            checksum = hashlib.sha256()
            with urllib.request.urlopen(url, timeout=60) as response, dest.open(
                "wb"
            ) as out:
                total = int(response.headers.get("Content-Length", 0))
                last = -1
                while block := response.read(256 * 1024):
                    if out.tell() + len(block) > 80_000_000:
                        raise ValueError("Fichier trop volumineux")
                    checksum.update(block)
                    out.write(block)
                    pc = min(100, int(100 * out.tell() / total)) if total else 0
                    if pc != last:
                        print("BLOCK", pc, flush=True)
                        last = pc
            if checksum.hexdigest() != expected:
                raise ValueError("Empreinte invalide : " + url.split("/")[-1])
            return
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2)


def unpack(dest):
    entries = json.loads(MANIFEST.read_text(encoding="utf-8"))
    wheel = dest.parent / "package.whl"
    for i, (url, expected) in enumerate(entries, 1):
        print(f'[{i}/{len(entries)}] {url.split("/")[-1]}', flush=True)
        download(url, wheel, expected)
        with zipfile.ZipFile(wheel) as z:
            for filename in z.namelist():
                if ".data/" in filename or not (
                    dest / filename
                ).resolve().is_relative_to(dest.resolve()):
                    raise ValueError("Paquet non pris en charge")
            z.extractall(dest)
        wheel.unlink()


def prepare(repair=False):
    if not repair and STAMP.is_file() and STAMP.read_text() == digest():
        return
    with tempfile.TemporaryDirectory(dir=RUNTIME) as tmp:
        stage = Path(tmp) / "new"
        stage.mkdir()
        unpack(stage)
        (stage / ".installed").write_text(digest())
        previous = Path(tmp) / "previous"
        if PACKAGES.exists():
            PACKAGES.rename(previous)
        try:
            stage.rename(PACKAGES)
        except OSError:
            if previous.exists():
                previous.rename(PACKAGES)
            raise


def run(*args):
    return subprocess.call(
        [sys.executable, "-X", "utf8", "-u", *args],
        cwd=ROOT,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def main():
    if (
        sys.platform != "win32"
        or sys.version_info[:2] != (3, 13)
        or sys.maxsize < 2**32
    ):
        raise RuntimeError("Utilisez LANCER.exe sur Windows x64.")
    repair = "--repair" in sys.argv
    ready = ROOT / "python" / ".local-ok"
    if (
        "--auto" in sys.argv
        and ready.exists()
        and STAMP.exists()
        and STAMP.read_text() == digest()
        and (ROOT / "translate-en_fr-1_9/model/model.bin").is_file()
    ):
        return 0
    ready.unlink(missing_ok=True)
    prepare(repair)
    if run("-c", "from PyQt5 import QtWidgets; import requests,sqlite3"):
        print(
            "Interface indisponible. Verifiez Microsoft Visual C++ x64 et extrayez de nouveau le ZIP."
        )
        return 1
    if run("install_argos.py", *(["--repair"] if "--model" in sys.argv else [])):
        print(
            "Mode local indisponible. Relancez l’installation. OpenAI est facultatif."
        )
        return 2
    ready.touch()
    print("Installation terminee. Mode local pret.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print("Installation interrompue :", exc)
        print(
            "Verifiez la connexion et extrayez le ZIP dans un dossier court accessible en ecriture."
        )
        sys.exit(1)
