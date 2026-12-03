"""Función 20: ver, editar y borrar lo que Her recuerda de vos (her.db, local).
  python memoria.py                     lista todo lo que sabe
  python memoria.py editar 3 "texto"    cambia el recuerdo 3
  python memoria.py borrar 3 5          borra los recuerdos 3 y 5
  python memoria.py borrar todo         borra todos (pregunta antes)
Con Her abierta, los cambios los ve la próxima vez que arranca; por voz: "¿qué sabés de mí?",
"olvidate de lo de mi hermana", "olvidate de todo lo que sabés de mí"."""
import sys

import memory


def main(args):
    if not args:
        known = memory.facts(include_expired=True)
        if not known:
            print("Her todavía no sabe nada de vos.")
        for fact_id, text in known:
            print(f"{fact_id:4d}  {text}")
        return
    cmd, rest = args[0], args[1:]
    if cmd == "editar" and len(rest) == 2 and rest[0].isdigit():
        memory.edit(int(rest[0]), rest[1])
        print(f"Recuerdo {rest[0]} cambiado.")
    elif cmd == "borrar" and rest == ["todo"]:
        if input(f"¿Borrar los {len(memory.facts(include_expired=True))} recuerdos? (s/n) ").strip().lower() == "s":
            memory.delete([i for i, _ in memory.facts(include_expired=True)])
            print("Borrados.")
    elif cmd == "borrar" and rest and all(r.isdigit() for r in rest):
        memory.delete([int(r) for r in rest])
        print(f"Borrados: {', '.join(rest)}.")
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
