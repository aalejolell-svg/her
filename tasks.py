"""TRAER 27 (del Jarvis viejo, task.start / progress / end): lo que Her está haciendo de fondo, en el HUD.
Uso: `with tasks.track("Buscando actualizaciones", kind="system"):` … o `t = tasks.start(...); tasks.end(t, ok)`.
Lo usan las cosas que tardan: Windows Update, ordenar carpetas y las misiones largas."""
import contextlib
import itertools
import time

import ui_bus

_seq = itertools.count(1)
running = {}


def start(label, kind="her"):
    now = int(time.time() * 1000)
    task = {"id": f"t{now}-{next(_seq)}", "kind": kind, "label": label, "state": "running", "created_at": now,
            "started_at": now, "cancellable": False, "owner": "Her"}
    running[task["id"]] = task
    ui_bus.send("task", phase="start", task=task)
    return task


def progress(task, fraction=None, text=None):
    task.update(progress=None if fraction is None else max(0.0, min(1.0, fraction)), progress_text=text)
    ui_bus.send("task", phase="progress", task=task)


def end(task, ok=True, error=None):
    running.pop(task["id"], None)
    task.update(state="completed" if ok else "failed", finished_at=int(time.time() * 1000))
    if error:
        task["error"] = {"code": "failed", "message": str(error)[:200]}
    ui_bus.send("task", phase="end", task=task, outcome="completed" if ok else "failed")


@contextlib.contextmanager
def track(label, kind="her"):
    t = start(label, kind)
    try:
        yield t
    except Exception as e:
        end(t, False, e)
        raise
    else:
        end(t, True)
