"""Catálogo 405: aislamiento (correr código que no es de Her en una caja cerrada).

Lo usa "correlo" (catálogo 384-389) y sirve para cualquier proceso que Her lance y no controle:
- carpeta propia: el script se copia a una carpeta temporal nueva y corre ahí (lo que escriba "al lado" queda ahí,
  no entre tus archivos); al terminar se borra esa carpeta temporal (solo esa, que creó Her);
- entorno limpio: sin variables con claves, tokens ni contraseñas, sin PYTHONPATH, Python aislado (-I);
- límites de Windows (Job Object): 512 MB de memoria, 1 solo proceso (no puede lanzar otros programas), 20 s de CPU;
  si Her se cierra, el proceso muere con ella;
- tiempo total: 30 s, después se corta.
"¿cómo corrés los scripts?" → te lo explica."""
import ctypes
import ctypes.wintypes as wt
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

EXPLAIN = re.compile(r"\bc[oó]mo (?:corr[eé]s|ejecut[aá]s) (?:los )?(?:scripts|programas|c[oó]digo)\b|\b(?:es|est[aá]) aislad[oa]\b|\bsandbox\b", re.I)
MEM_MB, CPU_S, WALL_S = 512, 20, 30
PY = getattr(sys, "_base_executable", sys.executable)   # el python.exe del venv es un lanzador que abre otro proceso: la caja no lo dejaría

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
JobObjectExtendedLimitInformation = 9
JOB_OBJECT_LIMIT_PROCESS_TIME = 0x2
JOB_OBJECT_LIMIT_ACTIVE_PROCESS = 0x8
JOB_OBJECT_LIMIT_PROCESS_MEMORY = 0x100
JOB_OBJECT_LIMIT_DIE_ON_UNHANDLED_EXCEPTION = 0x400
JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x2000
CREATE_SUSPENDED = 0x4
CREATE_NO_WINDOW = 0x08000000


class IO_COUNTERS(ctypes.Structure):
    _fields_ = [(n, ctypes.c_ulonglong) for n in ("Read", "Write", "Other", "ReadT", "WriteT", "OtherT")]


class BASIC(ctypes.Structure):
    _fields_ = [("PerProcessUserTimeLimit", ctypes.c_longlong), ("PerJobUserTimeLimit", ctypes.c_longlong),
                ("LimitFlags", wt.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t), ("MaximumWorkingSetSize", ctypes.c_size_t),
                ("ActiveProcessLimit", wt.DWORD), ("Affinity", ctypes.c_size_t), ("PriorityClass", wt.DWORD), ("SchedulingClass", wt.DWORD)]


class EXTENDED(ctypes.Structure):
    _fields_ = [("Basic", BASIC), ("Io", IO_COUNTERS), ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]


k32.CreateJobObjectW.restype = wt.HANDLE
k32.CreateJobObjectW.argtypes = [ctypes.c_void_p, wt.LPCWSTR]
k32.SetInformationJobObject.argtypes = [wt.HANDLE, ctypes.c_int, ctypes.c_void_p, wt.DWORD]
k32.AssignProcessToJobObject.argtypes = [wt.HANDLE, wt.HANDLE]
k32.OpenThread.restype = wt.HANDLE
k32.OpenThread.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ResumeThread.argtypes = [wt.HANDLE]
k32.CloseHandle.argtypes = [wt.HANDLE]


def _job():
    job = k32.CreateJobObjectW(None, None)
    if not job:
        raise OSError(ctypes.get_last_error(), "CreateJobObject")
    info = EXTENDED()
    info.Basic.LimitFlags = (JOB_OBJECT_LIMIT_PROCESS_MEMORY | JOB_OBJECT_LIMIT_ACTIVE_PROCESS | JOB_OBJECT_LIMIT_PROCESS_TIME |
                             JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE | JOB_OBJECT_LIMIT_DIE_ON_UNHANDLED_EXCEPTION)
    info.Basic.ActiveProcessLimit = 1
    info.Basic.PerProcessUserTimeLimit = CPU_S * 10_000_000   # en unidades de 100 ns
    info.ProcessMemoryLimit = MEM_MB * 1024 * 1024
    if not k32.SetInformationJobObject(job, JobObjectExtendedLimitInformation, ctypes.byref(info), ctypes.sizeof(info)):
        raise OSError(ctypes.get_last_error(), "SetInformationJobObject")
    return job


def _resume_all(pid):
    """Arranca el proceso (se creó suspendido para meterlo en la caja antes de que haga nada)."""
    import psutil
    for th in psutil.Process(pid).threads():
        h = k32.OpenThread(0x0002, False, th.id)   # THREAD_SUSPEND_RESUME
        if h:
            k32.ResumeThread(h)
            k32.CloseHandle(h)


def clean_env():
    env = {k: v for k, v in os.environ.items()
           if not re.search(r"KEY|TOKEN|SECRET|PASSWORD|PASSWD|CREDENTIAL|AUTH|COOKIE|SESSION", k, re.I) and not k.startswith("PYTHON")}
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def run_python(script, wall=WALL_S, extra_files=()):
    """Corre `script` (Path) aislado. Devuelve (código de salida, salida, errores, motivo si lo cortó)."""
    box = Path(tempfile.mkdtemp(prefix="her_caja_"))
    try:
        target = box / script.name
        shutil.copy2(script, target)
        for f in extra_files:
            shutil.copy2(f, box / Path(f).name)
        job = _job()
        p = subprocess.Popen([PY, "-I", "-X", "utf8", target.name], cwd=str(box), env=clean_env(),
                             stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             creationflags=CREATE_SUSPENDED | CREATE_NO_WINDOW)
        try:
            if not k32.AssignProcessToJobObject(job, int(p._handle)):
                p.kill()
                raise OSError(ctypes.get_last_error(), "AssignProcessToJobObject")
            _resume_all(p.pid)
            try:
                out, err = p.communicate(timeout=wall)
                why = None
            except subprocess.TimeoutExpired:
                p.kill()
                out, err = p.communicate()
                why = f"se pasó de {wall} segundos"
        finally:
            k32.CloseHandle(job)   # KILL_ON_JOB_CLOSE: si quedó algo, muere acá
        out = out.decode("utf-8", "replace").strip()
        err = err.decode("utf-8", "replace").strip()
        code = p.returncode
        if why is None and code in (0xC0000044, 0xC0000044 - (1 << 32)):   # STATUS_QUOTA_EXCEEDED: el tope de CPU del job
            why = f"usó más de {CPU_S} segundos de procesador (¿un bucle que no termina?)"
        if why is None and re.search(r"WinError 1816|Cuota insuficiente|quota", err, re.I):
            why = "quiso abrir otro programa, y en la caja no se puede"
        if why is None and re.search(r"MemoryError", err):
            why = f"quiso usar más de {MEM_MB} MB de memoria"
        return code, out, err, why
    finally:
        shutil.rmtree(box, ignore_errors=True)   # solo la caja temporal que creé


def handle(text):
    if not EXPLAIN.search(text):
        return None, None
    return (f"Los scripts que corro van en una caja: una carpeta temporal propia, sin tus claves, con {MEM_MB} MB de memoria, "
            f"sin poder abrir otros programas, {CPU_S} segundos de procesador y {WALL_S} de tiempo total. Y los que borran, mueven, "
            "usan internet o abren programas directamente no los corro: te los dejo para que los corras vos."), None
