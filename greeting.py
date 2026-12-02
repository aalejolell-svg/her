"""Función 12: saludar según la hora cuando Her arranca (mañana, tarde, noche y madrugada)."""
import random
from datetime import datetime

GREETINGS = {
    "mañana": ["Buen día, Ale.", "Buen día, Ale. ¿Arrancamos?", "¡Buen día! Acá estoy."],
    "tarde": ["Buenas tardes, Ale.", "Buenas tardes. Acá estoy, ¿en qué andás?", "¡Hola, Ale! Buenas tardes."],
    "noche": ["Buenas noches, Ale.", "Buenas noches. Acá estoy si me necesitás.", "¡Hola! Buenas noches, Ale."],
    "madrugada": ["¿Todavía despierto, Ale? Acá estoy.", "Hola, Ale. Es tarde, eh. Acá estoy igual."],
}


def part_of_day(now):
    h = now.hour
    return "madrugada" if h < 5 else "mañana" if h < 12 else "tarde" if h < 20 else "noche"


def greeting(now=None, short=False):
    """short: el saludo simple ("Buen día, Ale."), para cuando sigue otra frase."""
    options = GREETINGS[part_of_day(now or datetime.now())]
    return options[0] if short else random.choice(options)


if __name__ == "__main__":
    for h in (3, 8, 12, 15, 19, 20, 23):
        print(f"{h:2d} h: {greeting(datetime(2026, 1, 1, h))}")
