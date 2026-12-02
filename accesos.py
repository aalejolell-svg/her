"""Función 7: accesos directos para que Her arranque con doble clic y sola al iniciar Windows.
Correr una vez: python accesos.py  (con --quitar los borra)."""
import logging
import subprocess
import sys
from pathlib import Path

log = logging.getLogger("accesos")

HERE = Path(__file__).resolve().parent
PYTHON = HERE / ".venv" / "Scripts" / "python.exe"
NAME = "Her.lnk"


def folder(special):
    """Carpeta especial de Windows (el Escritorio puede estar en OneDrive)."""
    cmd = f"[Environment]::GetFolderPath('{special}')"
    return Path(subprocess.run(["powershell", "-NoProfile", "-Command", cmd],
                               capture_output=True, text=True, check=True).stdout.strip())


def make_shortcut(path, minimized):
    # Comando en línea, no un .ps1: la política de ejecución de PowerShell bloquea los scripts
    cmd = (f"$s = (New-Object -ComObject WScript.Shell).CreateShortcut('{path}'); "
           f"$s.TargetPath = '{PYTHON}'; $s.Arguments = 'her.py'; $s.WorkingDirectory = '{HERE}'; "
           f"$s.Description = 'Her, compañera de voz'; $s.WindowStyle = {7 if minimized else 1}; $s.Save()")
    subprocess.run(["powershell", "-NoProfile", "-Command", cmd], check=True)


def main():
    logging.basicConfig(filename=HERE / "her.log", level=logging.INFO, encoding="utf-8",
                        format="%(asctime)s.%(msecs)03d | %(name)s | %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
    import redact; redact.install()   # TRAER 34: el log sin datos sensibles
    # Escritorio: ventana normal, para ver la charla. Inicio de Windows: minimizada, para no molestar.
    targets = [(folder("Desktop") / NAME, False), (folder("Startup") / NAME, True)]
    for path, minimized in targets:
        if "--quitar" in sys.argv:
            path.unlink(missing_ok=True)
            log.info(f"Acceso borrado: {path}")
            print(f"Borrado: {path}")
        else:
            make_shortcut(path, minimized)
            log.info(f"Acceso creado: {path}")
            print(f"Creado: {path}")


if __name__ == "__main__":
    main()
