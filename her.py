"""Her: escucha, entiende, piensa y responde con voz."""
import ctypes
from datetime import datetime
import logging
import re
import sys
import threading
import time

import anticipate
import apps
import notify
import explain
import sarcasm
import memctl
import todos
import study
import routines
import selfdesc
import stop
import tone
import youtube
import news
import chats
import clip
import confirm
import power
import nightly
import wake
import recall
import missions
import metrics
import meetings
import messages
import languages
import notes
import studyplan
import trips
import activities
import security
import permissions
import creative
import modelchoice
import breakdown
import planrun
import verify
import troubleshoot
import toolpick
import research
import mediasort
import classes
import office
import versions
import scripts
import emailer
import calevents
import storage
import boot
import autonomy
import guard
import audit
import safemode
import checks
import sandbox
import profiles
import audionotes
import brain as brain_mod
import exams
import style
import companion
import desktop
import contextual
import recovery
import editfiles
import people
import projects
import autocomplete
import library
import conditions
import source
import contradict
import expiry
import algebra
import validate
import decide
import tutor
import calc
import activity
import makefiles
import week
import promises
import habits
import goals
import opinions
import backup
import lists
import commands
import control
import cooling
import ajedrez
import audioout
import audiodev
import procs
import startup
import pcinfo
import health
import displays
import perf
import keys
import shot
import context
import greeting
import journal
import media
import memory
import onboarding
import phrases
import growth
import honest
import initiative
import moods
import presence
import screen
import fileops
import files
import rgb
import tidy
import winmove
import sysinfo
import ui_bus
import prosody
import silence
import privacy
import reminders
import speak
import core
import holo
import transcribe
import vad
import world
from brain import Brain

log = logging.getLogger("her")

# En orden: despedida/no molestar, confirm (si Her preguntó "¿lo cierro?", la próxima frase es la respuesta),
# recordatorios ("avisame en 5 minutos que pause la música" no es pausar ahora), música y programas
LOCAL = (stop.handle, wake.handle, profiles.handle, safemode.handle, exams.handle, ajedrez.handle, core.handle, holo.handle, autonomy.handle, guard.handle, audit.handle, checks.handle, sandbox.handle, permissions.handle, planrun.handle, verify.handle, troubleshoot.handle, classes.handle, office.handle, versions.handle, scripts.handle, emailer.handle, calevents.handle, storage.handle, boot.handle, research.handle, trips.handle, presence.handle, study.handle, recovery.handle, companion.handle, style.handle, languages.handle, library.handle, selfdesc.handle, autocomplete.handle, validate.handle, contextual.handle, desktop.handle, expiry.handle, contradict.handle, source.handle, algebra.handle, decide.handle, tutor.handle, calc.handle, metrics.handle, commands.handle, privacy.handle, honest.handle, sarcasm.handle, initiative.handle, tone.handle, screen.handle, cooling.handle, sysinfo.handle, explain.handle, clip.handle, nightly.handle, power.handle, procs.handle, startup.handle, pcinfo.handle, health.handle, displays.handle, perf.handle, activity.handle, rgb.handle, confirm.handle, routines.handle, missions.handle, conditions.handle, meetings.handle, creative.handle, breakdown.handle, audionotes.handle, activities.handle, security.handle, reminders.handle, week.handle, promises.handle, people.handle, messages.handle, notes.handle, studyplan.handle, projects.handle, goals.handle, habits.handle, lists.handle, todos.handle, backup.handle, memctl.handle, memory.handle, journal.handle,
         phrases.handle, notify.handle, youtube.handle, news.handle, audiodev.handle, audioout.handle, mediasort.handle, media.handle, tidy.handle, editfiles.handle, makefiles.handle, fileops.handle, files.handle, winmove.handle, keys.handle, shot.handle, apps.handle)


def already_running():
    """Una sola Her a la vez: si arrancó con Windows y hacés doble clic, no se abre otra
    (dos copias se pelearían por el mic y no entran en la GPU)."""
    global _mutex   # se mantiene abierto mientras Her vive
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _mutex = kernel32.CreateMutexW(None, False, r"Local\HerCompanera")
    return ctypes.get_last_error() == 183   # ERROR_ALREADY_EXISTS


def presence_state():
    return {"dnd": "dnd", "sleep": "sleep"}.get(presence.state, "idle")


def show_reminders():
    """Función 34: lo pendiente, para el panel de avisos."""
    titles = {"timer": "Timer", "alarm": "Alarma"}
    events = [{"id": i, "title": titles.get(k, m), "start": int(w.timestamp() * 1000)} for i, w, k, m in reminders.pending()]
    events = sorted(events + anticipate.calendar_events(), key=lambda e: e["start"])[:6]
    ui_bus.send("reminders", events=events)


def _deep(brain, voice, text, facts, model):
    """Catálogo 11: avisa y le pasa la pregunta difícil al modelo grande; None si falla (sigue el de siempre)."""
    speak.say(voice, "Dame un segundo, que lo pienso bien.")
    try:
        return brain.deep(f"{text}\n{facts}", model)
    except Exception as e:
        log.warning(f"El modelo grande falló ({e}), sigo con el de siempre")
        return None


def _echo(pieces):
    """Muestra cada pedazo en pantalla a medida que se dice."""
    for p in pieces:
        print(p, end=" ", flush=True)
        yield p


def local_command(text):
    """Órdenes que Her hace sola, sin pasar por el cerebro (más rápido): (respuesta, algo_para_después) o (None, None)."""
    meant = autocomplete.complete(text)   # catálogo 103: la respuesta a "¿a qué hora?" completa la orden a medias
    if meant == "__autocomplete_cancel__":
        return "Bueno, nada.", None
    meant = context.rewrite(commands.apply(meant))   # catálogo 102: alias; TRAER 10: "más" tras el volumen, "no, Discord" tras "abrí Spotify"
    if meant != text:
        log.info(f"Contexto: {text!r} = {meant!r}")
    if steps := compound_steps(meant):   # TRAER 35: "abrí Spotify y bajá el volumen"
        done = [(s, *local_command(s)) for s in steps]
        if any(a for _, a, _ in done):
            afters = [f for _, _, f in done if f]
            said = " ".join(a if a else f"«{s}» no lo puedo hacer sola." for s, a, _ in done)
            return said, ((lambda: [f() for f in afters]) if afters else None)
    blocked = False
    for handler in LOCAL:
        if safemode.blocks(handler.__module__) or profiles.blocks(handler.__module__):   # 413 modo seguro, 407 invitado
            blocked = True
            continue
        try:
            answer, after = handler(meant)
        except Exception as e:
            log.warning(f"{handler.__module__} falló ({e})")
            recovery.failed(handler.__module__, text, e)   # catálogo 19: queda anotado y el cerebro se entera
            continue
        if answer:
            global last_local
            last_local = handler.__module__
            metrics.count("orden." + last_local)
            commands.record(meant, last_local)   # catálogo 99-101: historial, repetir y favoritos
            checks.note(last_local)   # catálogo 420: lo que se puede deshacer
            context.note(handler.__module__, meant)
            return answer, after
    if blocked and safemode.active() and toolpick.IMPERATIVE.match(meant):
        return safemode.refusal(), None   # parece una orden para algo bloqueado: lo digo en vez de mandarlo al cerebro
    if blocked and profiles.guest() and toolpick.IMPERATIVE.match(meant):
        return profiles.refusal(), None
    if not safemode.active() and not profiles.guest():
        answer, after = toolpick.run(meant, local_command)   # catálogo 12: la misma orden con otras palabras
        if answer:
            return answer, after
    context.note(None, text)
    return None, None


last_local = None
VERB = re.compile(r"^(?:abr[ií]|cerr[aá]|pon[eé]|baj[aá]|sub[ií]|dec[ií]me|mostr[aá]|mand[aá]|pas[aá]|busc[aá]|le[eé]me|sac[aá]|"
                  r"hac[eé]|maximiz[aá]|minimiz[aá]|apag[aá]|prend[eé]|silenci[aá]|paus[aá]|segu[ií]|anot[aá]|agreg[aá]|copi[aá]|"
                  r"apret[aá]|guard[aá]|mov[eé]|orden[aá]|cambi[aá]|traeme|deten[eé]|par[aá]|reanud[aá]|qu[eé]|cu[aá]nt)\w*\b", re.I)


def compound_steps(text):
    """TRAER 35: parte una orden compuesta solo si cada pedazo empieza con un verbo de orden (y no hay dos puntos,
    que son de "escribí: …" o "anotá: …")."""
    if ":" in text or (" y " not in text and "," not in text):
        return None
    parts = [p.strip(" ¿?¡!.") for p in routines.SPLIT.split(text.strip(" .!"))]
    parts = [p for p in parts if p]
    return parts if len(parts) >= 2 and all(VERB.match(p) for p in parts) else None


def _routine_step(step):
    """TRAER 31: un paso de una rutina = una orden local de Her (con lo que tenga para después)."""
    answer, after = local_command(step)
    if after:
        after()
    return answer


routines.run_local = _routine_step
commands.run_local = local_command
recovery.run_local = local_command
commands.last_said = lambda: clip.last_said[0]
PRIVATE_LOCAL = {"notify", "explain", "clip", "fileops"}   # lo que leen de tus notificaciones queda privado: nunca va a Claude


def main():
    logging.basicConfig(filename="her.log", level=logging.INFO, encoding="utf-8",
                        format="%(asctime)s.%(msecs)03d | %(name)s | %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
    import redact; redact.install()   # TRAER 34: el log sin datos sensibles
    metrics.install()   # TRAER 42: cuenta avisos y fallas por módulo
    if already_running():
        log.info("Ya hay una Her corriendo, no abro otra")
        print("Her ya está corriendo.")
        time.sleep(3)
        sys.exit(0)
    if backup.apply_pending():   # catálogo 130: "restaurá el respaldo de ayer" se aplica acá
        print("Volví al respaldo que pediste.")
    backup.daily()               # una copia por día de her.db
    print("Despertando a Her...")
    ui_bus.launch()   # nivel 5: la pantalla, en otro proceso (si falla, Her anda igual)
    t = time.perf_counter()
    retake = chats.start_retake()   # en paralelo con la carga de modelos: no demora el arranque
    journal.catch_up()   # bitácora de los días anteriores, en segundo plano
    growth.catch_up()    # función 28: una vez por semana, lo que aprendió de cómo charlar con vos
    last = chats.last_chat()
    stt = transcribe.load_model()
    voice = speak.load_voice()
    first_time = onboarding.pending()   # función 19: la primera vez, charla de presentación
    extra = [memory.prompt_block(), phrases.prompt_block(), growth.prompt_block(), moods.prompt_block()]
    extra += [chats.context_block(last)] if last else []
    extra += [onboarding.INSTRUCTION] if first_time else []
    brain = Brain(" ".join(extra))
    control.brain = brain              # TRAER 43: paneles Comandos y Ajustes del HUD
    control.try_hook = lambda t: local_command(t)[0]
    control.apply_saved()
    safemode.boot_flag()   # catálogo 413: python her.py --seguro
    audit.install()   # catálogo 414: cada cambio de permiso queda anotado
    control.test_say = lambda t, i: speak.say_on(voice, t, i)   # «Probar» una salida
    control.serve()   # el HUD (ui.py, otro proceso) le pide acá Comandos, Ajustes y /metrics
    explain.brain = brain
    study.brain = brain
    apps.preload()
    news.start()    # TRAER 28: titulares de fondo
    recall.start(chats.SESSION)   # TRAER 38: memoria semántica de charlas viejas
    files.start()   # función 42: índice de tus archivos, en segundo plano
    log.info(f"Her lista en {time.perf_counter() - t:.1f} s")
    line = retake()   # "¿Cómo te fue en la entrevista?"
    hello = greeting.greeting(short=True) + " " + line if line else greeting.greeting()
    if crashed := boot.check_previous():   # catálogo 302-308: si la otra vez se cerró de golpe
        hello += " " + crashed
    boot.start()
    core.assemble()   # MOTOR 1: el núcleo se arma desde pedazos al arrancar
    core.start()      # y mira las ventanas nuevas / se duerme si no estás
    if first_time:
        hello = onboarding.INTRO
    screen.sync()   # la pantalla recupera subtítulos, forma, etc.
    log.info(f"Saludo: {hello!r}")
    print(f"💬 Her: {hello}")
    speak.say(voice, hello)
    silence.her_said(hello)   # "¿cómo te fue en la entrevista?" también cuenta como pregunta
    def remind(text):
        if profiles.hold(text):   # catálogo 407: con un invitado, tus avisos esperan a que vuelvas
            return
        ui_bus.send("notice", text=text)
        core.urgent(text)   # MOTOR 1: lo urgente pone el núcleo en alerta roja
        speak.say(voice, text)
        show_reminders()
    reminders.start(remind)   # después del saludo: lo vencido se avisa en orden
    anticipate.start(remind, quiet=lambda: presence.state != "awake")   # función 44: 10 min antes
    promises.start(remind, quiet=lambda: presence.state != "awake")   # catálogo 243: el día que vence
    activity.start(routines.idle_seconds)   # catálogo 259: en qué programas estuviste
    algebra.warm()   # catálogo 362: sympy carga de fondo (~0,5 s)
    conditions.start(remind)   # catálogo 108: "avisame si…"
    people.start(remind, quiet=lambda: presence.state != "awake")   # catálogo 121: cumpleaños
    companion.start(remind)   # catálogo 31: acompañar actividades largas
    exams.start(remind)   # catálogo 213: avisos de tiempo del simulacro
    studyplan.start(remind, quiet=lambda: presence.state != "awake")   # catálogo 218
    trips.start(remind, quiet=lambda: presence.state != "awake")   # catálogo 238: aviso el día antes
    security.start()   # catálogo 258: estado de Defender/firewall precalculado
    classes.start(remind, quiet=lambda: presence.state != "awake")   # catálogo 208: aviso antes de clase
    scripts.start(remind)   # catálogo 384-389: scripts
    storage.start(remind)   # catálogo 397: qué ocupa lugar
    checks.start(remind, local_command)   # catálogo 418-420: comprobar, reintentar, deshacer
    office.start(remind)   # catálogo 376-380: documentos, presentaciones, planillas e informes
    research.start(remind)   # catálogo 173-190: investigación web de fondo
    audionotes.start(remind, lambda: stt)   # catálogo 197: transcribir audios con el mismo Whisper
    habits.start(remind, quiet=lambda: presence.state != "awake")   # catálogo 233: aviso de las 21
    audiodev.say = remind   # se desconectaron los auriculares / volvieron
    audiodev.watch()
    health.say = remind   # TRAER 16: la respuesta de Windows Update llega después
    perf.start(remind, quiet=lambda: presence.state != "awake")   # TRAER 18: historial y alertas de recursos
    routines.say = remind      # TRAER 31: rutinas con horario y al arrancar
    routines.start()
    missions.say = remind      # TRAER 39: avisa cuando termina una misión de fondo
    nightly.start(remind, routines.idle_seconds)   # TRAER 33: "¿estás despierto?" de madrugada
    show_reminders()

    def said_alone(text):   # función 27: lo que dijo por iniciativa queda en la charla y el cerebro lo sabe
        chats.log_turn("her", text)
        ui_bus.send("notice", text=text)
        memory._notes.append(f"hace un momento, por tu cuenta, le dijiste a ale: «{text}»")
    initiative.start(lambda text: speak.say(voice, text), said_alone)

    lock = threading.Lock()   # un turno por vez: hablado o escrito

    def turn(text, audio, stt_ms):
        """Un turno de charla con lo que dijo (o escribió) ale."""
        nonlocal first_time
        heard, text = text, wake.gate(text, audio is not None)   # TRAER 36: con palabra clave, solo lo que la nombra
        if text is None:
            log.info(f"Oyó sin palabra clave, no contesta: {heard!r}")
            print(f"\r👂 {heard}")
            return
        wake.answered()
        if presence.ignoring(text):   # despedida o no molestar: escucha, pero no contesta
            log.info(f"Oyó ({presence.state}, no contesta): {text!r}")
            print(f"\r💤 {text}")
            return
        log.info(f"Oyó: {text!r}")
        ui_bus.send("chat", who="ale", text=text)
        ui_bus.send("state", state="thinking")
        hush = silence.ale_speaks()   # función 25: si su pregunta quedó colgada, no insiste
        print(f"\r🧑 {text}")
        t = time.perf_counter()
        voice_hint = prosody.read(audio, text) if audio is not None else ""   # función 30: ánimo por la voz (y aprende tu voz habitual)
        answer, after = local_command(text)
        facts_ms = 0
        private = False
        streamed = False
        guest = profiles.guest()   # catálogo 407: con un invitado, nada de lo de Ale
        if answer:
            who = "local"
            private = last_local in PRIVATE_LOCAL
        elif guest:
            answer, who = profiles.answer(text), "claude (invitado)"
            log.info(f"Orden: {'(privado)' if private else repr(answer)}")
        else:
            facts = world.context(text) + hush + honest.hint() + sarcasm.hint() + control.address_hint() + opinions.hint(text) + tutor.hint(text) + decide.hint(text) + troubleshoot.hint(text) + safemode.hint() + recovery.hint(text) + companion.hint() + style.hint() + exams.hint() + languages.hint() + (f"\n{voice_hint}" if voice_hint else "")   # hora; clima si preguntás
            facts_ms = (time.perf_counter() - t) * 1000
            t = time.perf_counter()
            private = privacy.is_private(text)
            facts += recall.hint(text, private_ok=private)   # TRAER 38: lo privado solo para Qwen
            if private:   # salud, plata, claves, íntimo o marcado: solo Qwen, nunca Claude
                answer, who = brain.ask_local(f"{text}\n{facts}",
                                              memory.private_block() + " " + moods.prompt_block(private=True))
            elif (big := modelchoice.pick(text, brain_mod.CLAUDE_MODEL)) and (deep := _deep(brain, voice, text, facts, big)):
                answer, who = deep   # catálogo 11: la pensó el modelo grande
            else:   # función 23: Her empieza a decir la 1ª frase mientras Claude escribe el resto
                facts += "".join(f"\n[Memoria: {n}.]" for n in memory.take_notes())   # lo que se olvidó
                pieces = brain.stream(f"{modelchoice.strip(text)}\n{facts}")
                print("💬 Her: ", end="", flush=True)
                voice_ms = speak.say(voice, _echo(pieces))
                for _ in pieces:   # si la interrumpiste, igual se termina de recibir la respuesta
                    pass
                answer, who = brain.last
                brain_ms, voice_ms = speak.first_text_ms, voice_ms - speak.first_text_ms
                streamed = True
            saved = memory.TAG.search(answer)
            answer = memory.extract(answer, private)   # las líneas RECORDAR se guardan y no se dicen
            answer = moods.extract(answer, private)    # función 29: y las de ÁNIMO
            opinions.remember(answer)                  # catálogo 24: lo que opinó, para ser coherente
            answer = tutor.extract(answer)             # catálogo 210: la respuesta del ejercicio se guarda, no se dice
            if private and not saved and not text.rstrip().endswith("?"):
                memory.add("ale dijo: " + text, private=True)   # Qwen no siempre marca qué recordar
        if streamed:
            print(f" ({who})")
        else:
            brain_ms = (time.perf_counter() - t) * 1000
            print(f"💬 Her ({who}{', privado' if private else ''}): {answer}")
            voice_ms = speak.say(voice, answer)
        if speak.interrupted:   # función 22: la cortaste; lo que dijiste encima ya viene como próximo turno
            print("   ✋ (la interrumpiste)")
            answer += " [ale me interrumpió]"
        if not guest:   # la charla del invitado no queda en tu historial
            chats.log_turn("ale", text, private)
            chats.log_turn("her", answer, private)
        core.react(text, answer)   # MOTOR 1: se despierta y deja la cara del final
        clip.last_said[0] = answer   # TRAER 11: "copiá lo que dijiste"
        silence.her_said(answer)
        initiative.touch()
        if first_time and onboarding.check_done():
            first_time = False
        if after:
            after()   # ej. silenciar: después de avisar, si no Her no se escucha
        # Total = desde que te callaste hasta que Her empieza a sonar
        total = vad.END_MS + stt_ms + facts_ms + brain_ms + voice_ms
        log.info(f"Turno: silencio {vad.END_MS} + whisper {stt_ms:.0f} + datos {facts_ms:.0f} "
                 f"+ {who} {brain_ms:.0f} + voz {voice_ms:.0f} = {total:.0f} ms")
        if audio is not None:   # TRAER 42: métricas internas (solo etapas y ms, nunca el texto)
            metrics.record("whisper", stt_ms)
            metrics.record("turno", total)
        else:
            metrics.record("escrito", total - vad.END_MS)
        if facts_ms:
            metrics.record("datos", facts_ms)
        metrics.record(who, brain_ms)
        metrics.record("voz", voice_ms)
        ui_bus.send("chat", who="her", text=answer.replace(" [ale me interrumpió]", ""))
        ui_bus.send("state", state=presence_state(), detail=f"Último turno: {total / 1000:.1f} s ({who})")
        show_reminders()
        print(f"   ⏱  {total / 1000:.1f} s (silencio {vad.END_MS} · whisper {stt_ms:.0f} · datos {facts_ms:.0f} · "
              f"{who} {brain_ms:.0f} · voz {voice_ms:.0f} ms)")

    def typed(text):   # pedidos escritos en la paleta o el buscador del HUD: igual que si los dijera
        with lock:
            print("⌨  ", end="")
            turn(text, None, 0)
    ui_bus.listen_commands(typed, say=lambda t: speak.say(voice, t))   # TRAER 41: el rival del ajedrez

    try:
        for event, audio in vad.listen():
            initiative.touch()   # alguien habla: la iniciativa espera
            if event == "start":
                ui_bus.send("state", state="listening")
                print("🎙  ...", end="", flush=True)
                threading.Thread(target=transcribe.wake, args=(stt,), daemon=True).start()
                continue
            t = time.perf_counter()
            text = transcribe.transcribe(stt, audio)
            stt_ms = (time.perf_counter() - t) * 1000
            if not text:
                log.info(f"Ruido descartado (whisper {stt_ms:.0f} ms)")
                ui_bus.send("state", state=presence_state())
                print("\r(ruido, lo ignoro)")
                continue
            with lock:
                turn(text, audio, stt_ms)
    except KeyboardInterrupt:
        print("\nChau.")


if __name__ == "__main__":
    main()
