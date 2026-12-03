"""Prueba visual del HUD (MOTORES.md): arma el HUD en una carpeta aparte, lo sirve en otro puerto con eventos propios y
saca capturas con Edge sin ventana (headless, WebGPU). Nunca toca el HUD que está abierto ni hud/dist.

  python tools_hudshot.py build                      → arma hud en scratch/hud_test
  python tools_hudshot.py shot salida.png [eventos.json] [espera_ms] [ancho] [alto]
     eventos.json: lista de [ms, {"k": ..., ...}] que se mandan al HUD a esos milisegundos (como ui_bus.send).
     También acepta "@fps" como último evento para medir cuadros por segundo."""
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).parent
TEST = Path(r"C:\Users\alejo\AppData\Local\Temp\claude\347a5afa379dfe21\c6afe7b8-c4f8-44bd-a1a1-ceb23bd8b309\scratchpad\hud_test")
VITE = Path(r"C:\Users\alejo\Desktop\jarvis2.0\packages\hud-scene\node_modules\.bin\vite.CMD")
PORT = 47912


def build():
    TEST.mkdir(parents=True, exist_ok=True)
    cfg = TEST.parent / "vite.test.mjs"
    src = (HERE / "hud" / "vite.config.mjs").read_text(encoding="utf-8")
    src = src.replace("const here = (p) => fileURLToPath(new URL(p, import.meta.url));",
                      f"const here = (p) => fileURLToPath(new URL(p, 'file:///{(HERE / 'hud').as_posix()}/'));")
    src = src.replace("build: { outDir: 'dist'", f"build: {{ outDir: '{TEST.as_posix()}'")
    src = src.replace("rmSync(here('./dist/assets')", f"rmSync('{(TEST / 'assets').as_posix()}'")
    cfg.write_text(src, encoding="utf-8")
    t = time.time()
    r = subprocess.run([str(VITE), "build", "--config", str(cfg)], cwd=str(VITE.parent.parent.parent), capture_output=True, text=True, shell=True)
    print(r.stdout[-2000:], r.stderr[-3000:])
    print(f"build {'ok' if r.returncode == 0 else 'FALLÓ'} en {time.time() - t:.1f} s")
    return r.returncode == 0


def serve():
    import hud_server
    hud_server.ROOT = TEST
    hud_server.PORT = PORT
    hud_server._recent.clear()
    return hud_server.serve(), hud_server


def shot(out, events=None, wait_ms=4000, w=1280, h=800):
    from playwright.sync_api import sync_playwright
    server, hs = serve()
    evs = json.loads(Path(events).read_text(encoding="utf-8")) if events else []
    fps_probe = evs and evs[-1] == "@fps"
    evs = [e for e in evs if e != "@fps"]
    logs = []
    with sync_playwright() as p:
        b = p.chromium.launch(channel="msedge", headless=True,
                              args=["--enable-unsafe-webgpu", "--enable-features=Vulkan", "--use-angle=d3d11", "--ignore-gpu-blocklist"])
        page = b.new_page(viewport={"width": w, "height": h})
        page.on("console", lambda m: logs.append(f"{m.type}: {m.text}"))
        page.on("pageerror", lambda e: logs.append(f"ERROR: {e}"))
        page.goto(f"http://127.0.0.1:{PORT}/index.html?role=presence&boot=skip")
        t0 = time.time()
        pending = sorted(evs, key=lambda e: e[0])
        shots = []
        while time.time() - t0 < wait_ms / 1000:
            now = (time.time() - t0) * 1000
            while pending and pending[0][0] <= now:
                ms, msg = pending.pop(0)
                if msg.get("k") == "@shot":
                    name = Path(out).with_name(Path(out).stem + f"_{msg.get('name', int(ms))}.png")
                    page.screenshot(path=str(name)); shots.append(name.name)
                else:
                    hs.publish(msg)
            page.wait_for_timeout(30)
        if fps_probe:
            fps = page.evaluate("""() => new Promise(r => { let n = 0; const t0 = performance.now();
                const f = () => { n++; if (performance.now() - t0 < 2000) requestAnimationFrame(f); else r(n / 2); }; requestAnimationFrame(f); })""")
            print("fps:", fps)
        page.screenshot(path=out)
        if os.environ.get("HUD_EVAL"):
            print("eval:", page.evaluate(os.environ["HUD_EVAL"]))
        backend = page.evaluate("() => (navigator.gpu ? 'webgpu disponible' : 'sin webgpu')")
        b.close()
    server.shutdown()
    print("backend:", backend, "| capturas:", shots + [Path(out).name])
    for l in logs[-15:]:
        print("  ", l[:300])


if __name__ == "__main__":
    if sys.argv[1] == "build":
        sys.exit(0 if build() else 1)
    a = sys.argv[2:]
    shot(a[0], a[1] if len(a) > 1 and a[1] != "-" else None, int(a[2]) if len(a) > 2 else 4000,
         int(a[3]) if len(a) > 3 else 1280, int(a[4]) if len(a) > 4 else 800)
