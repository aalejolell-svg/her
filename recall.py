"""TRAER 38 (del Jarvis viejo, me03-hybrid-rag): memoria semántica.
En cada turno que va al cerebro, Her busca en las charlas viejas y en lo que sabe de vos lo que tenga que ver
con lo que dijiste (por palabras y por significado: "¿te acordás del viaje?" encuentra "me voy a Bariloche")
y se lo pasa como recuerdo. Todo local: los vectores los hace paraphrase-multilingual en Ollama y quedan en her.db.
Lo privado solo se recuerda en las respuestas de Qwen, nunca va a Claude. Si el modelo tarda más de 150 ms,
busca solo por palabras (el ⏱ no sube)."""
import json
import logging
import math
import re
import sqlite3
import threading
import time
import unicodedata
import urllib.request
from collections import Counter

import numpy as np

import chats
import memory

log = logging.getLogger("recall")

EMBED = "http://127.0.0.1:11434/api/embed"   # 127.0.0.1: "localhost" tarda 2 s en Windows
MODEL = "paraphrase-multilingual"   # entiende castellano (nomic-embed-text no distinguía)
QUERY_TIMEOUT = 0.15
STOP = set("el la los las un una unos unas de del al a en y o que qué es son fue ser con por para como cómo me te se lo le "
           "mi tu su mis tus sus ya no sí si pero más muy esto eso este esta ese esa hay tengo tenés vos yo ale her "
           "decime contame sabés acordás acuerdas".split())
_docs = []        # [(clave, texto, privado, cuándo)]
_vecs = {}        # clave -> vector normalizado
_lock = threading.Lock()


def _plain(s):
    s = unicodedata.normalize("NFKD", s.lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def _tokens(s):
    return [w for w in re.findall(r"\w{3,}", _plain(s)) if w not in STOP]


def _embed(texts, timeout):
    body = json.dumps({"model": MODEL, "input": texts, "keep_alive": "24h"}).encode()
    req = urllib.request.Request(EMBED, body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        vs = np.array(json.loads(r.read())["embeddings"], dtype=np.float32)
    return vs / np.maximum(np.linalg.norm(vs, axis=1, keepdims=True), 1e-9)


def _db():
    con = sqlite3.connect(chats.DB)
    con.execute("CREATE TABLE IF NOT EXISTS embeds2 (key TEXT PRIMARY KEY, vec BLOB)")
    return con


def load(current_session=None):
    """Arma la lista de recuerdos: cada pregunta tuya con la respuesta de Her, y cada dato que sabe de vos."""
    with chats._db() as con:
        rows = con.execute("SELECT id, ts, session, who, text, private FROM turns ORDER BY id").fetchall()
    docs = []
    for i, (tid, ts, sess, who, text, priv) in enumerate(rows):
        if who != "ale" or sess == current_session:
            continue
        reply = rows[i + 1] if i + 1 < len(rows) and rows[i + 1][3] == "her" else None
        body = f"ale dijo «{text}»" + (f"; Her contestó «{reply[4][:200]}»" if reply else "")
        docs.append((f"t{tid}", body, bool(priv or (reply and reply[5])), ts))
    with memory._db() as con:
        for fid, text, priv in con.execute("SELECT id, text, private FROM facts").fetchall():
            docs.append((f"f{fid}", f"dato: {text}", bool(priv), None))
    with _lock:
        _docs[:] = docs
    return docs


def index():
    """Calcula los vectores que falten (de fondo) y los guarda en her.db."""
    with _db() as con:
        for key, blob in con.execute("SELECT key, vec FROM embeds2"):
            _vecs[key] = np.frombuffer(blob, dtype=np.float32)
    todo = [(k, t) for k, t, _, _ in _docs if k not in _vecs]
    for i in range(0, len(todo), 32):
        part = todo[i:i + 32]
        try:
            vs = _embed([t for _, t in part], timeout=60)
        except Exception as e:
            log.info(f"Sin vectores por ahora ({e}): busco solo por palabras")
            return
        with _db() as con:
            for (k, _), v in zip(part, vs):
                _vecs[k] = v
                con.execute("INSERT OR REPLACE INTO embeds2 VALUES (?, ?)", (k, v.tobytes()))


def _bm25(query, docs, k1=1.4, b=0.75):
    q = set(_tokens(query))
    if not q or not docs:
        return {}
    toks = [_tokens(t) for _, t, _, _ in docs]
    avg = sum(map(len, toks)) / len(toks) or 1
    df = Counter(w for ts in toks for w in set(ts))
    n = len(docs)
    out = {}
    for (key, *_), ts in zip(docs, toks):
        tf = Counter(ts)
        s = sum(math.log(1 + (n - df[w] + 0.5) / (df[w] + 0.5)) * tf[w] * (k1 + 1) / (tf[w] + k1 * (1 - b + b * len(ts) / avg))
                for w in q if w in tf)
        if s > 0:
            out[key] = s
    return out


def search(query, private_ok=False, n=3):
    """[(texto, cuándo)] de lo más parecido. Mezcla palabras (BM25) y significado (vectores) por posición (RRF)."""
    with _lock:
        docs = [d for d in _docs if private_ok or not d[2]]
    if not docs:
        return []
    lex = _bm25(query, docs)
    sem = {}
    if _vecs:
        try:
            qv = _embed([query], timeout=QUERY_TIMEOUT)[0]
            for key, *_ in docs:
                if key in _vecs:
                    sem[key] = float(_vecs[key] @ qv)
        except Exception:
            pass   # lento o apagado: solo palabras
    rank = Counter()
    for scores, floor in ((lex, 1.0), (sem, 0.35)):   # lo que no se parece de verdad no cuenta
        good = sorted((k for k, s in scores.items() if s >= floor), key=lambda k: -scores[k])
        for pos, k in enumerate(good[:10]):
            rank[k] += 1 / (60 + pos)
    by_key = {d[0]: d for d in docs}
    return [(by_key[k][1], by_key[k][3]) for k, _ in rank.most_common(n)]


def hint(query, private_ok=False):
    hits = search(query, private_ok)
    if not hits:
        return ""
    return "".join(f"\n[Recuerdo{' del ' + ts[:10] if ts else ''}: {t}.]" for t, ts in hits)


def start(current_session=None):
    def run():
        load(current_session)
        index()
        log.info(f"Memoria semántica: {len(_docs)} recuerdos, {len(_vecs)} con vector")
    threading.Thread(target=run, daemon=True).start()
