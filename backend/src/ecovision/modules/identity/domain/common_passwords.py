"""[H] Contraseñas comunes o fáciles de adivinar (ADR-0008, API_DESIGN `/auth/password`).

Lista corta escrita para este proyecto (no copiada de terceros): palabras base que la gente usa con
números o símbolos alrededor, más secuencias y repeticiones. No se consulta ningún servicio externo
de contraseñas filtradas: enviaría datos del personal fuera (aunque fuera un prefijo de hash).
shortcut: no cubre diccionarios grandes de filtraciones; ampliar la lista si el piloto lo pide.
"""

import re
import unicodedata

# Palabras que, solas o repetidas, con números o símbolos alrededor, no hacen segura una contraseña.
_BASE_WORDS = frozenset(
    {
        # genéricas
        "password",
        "passw",
        "contrasena",
        "clave",
        "secreto",
        "secret",
        "admin",
        "administrador",
        "administrator",
        "usuario",
        "user",
        "root",
        "default",
        "master",
        "welcome",
        "bienvenido",
        "bienvenida",
        "letmein",
        "changeme",
        "cambiar",
        "cambiame",
        "test",
        "prueba",
        "pruebas",
        "demo",
        "login",
        "acceso",
        "entrar",
        "temporal",
        # teclado
        "qwerty",
        "qwertyuiop",
        "asdf",
        "asdfgh",
        "asdfghjkl",
        "zxcvbnm",
        "qazwsx",
        "qwertz",
        "azerty",
        "abc",
        "abcd",
        "abcdef",
        "abcdefg",
        # proyecto y lugar
        "ecovision",
        "medellin",
        "colombia",
        "antioquia",
        "tejelo",
        "castilla",
        "robledo",
        "aburra",
        "emvarias",
        "alcaldia",
        "basura",
        "reciclaje",
        "reciclar",
        # afecto, fe y nombres frecuentes
        "teamo",
        "tequiero",
        "iloveyou",
        "amor",
        "amorcito",
        "corazon",
        "familia",
        "dios",
        "diosesamor",
        "jesus",
        "jesucristo",
        "maria",
        "princesa",
        "princess",
        "angel",
        "bebe",
        "mama",
        "papa",
        "hijo",
        "hija",
        "sofia",
        "valentina",
        "santiago",
        "sebastian",
        "alejandro",
        "daniel",
        "camila",
        "juan",
        "carlos",
        "andres",
        # deporte y cultura
        "futbol",
        "football",
        "soccer",
        "nacional",
        "atleticonacional",
        "dim",
        "independiente",
        "millonarios",
        "america",
        "junior",
        "superman",
        "batman",
        "pokemon",
        "naruto",
        "dragon",
        "monkey",
        "shadow",
        "sunshine",
        "starwars",
    }
)

_LETTERS = re.compile(r"[a-z]+")


def _normalize(password: str) -> str:
    """Minúsculas, sin tildes ni eñes (contraseña → contrasena), como está escrita la lista."""
    return unicodedata.normalize("NFKD", password.lower()).encode("ascii", "ignore").decode()


def _is_sequence(text: str) -> bool:
    """123456789012, abcdefghijkl, 987654321098: cada carácter es el siguiente o el anterior."""
    steps = {(ord(b) - ord(a)) for a, b in zip(text, text[1:], strict=False)}
    digits_wrap = text.isdigit() and steps <= {1, -9} or text.isdigit() and steps <= {-1, 9}
    return steps in ({1}, {-1}) or digits_wrap


def _made_of_base_words(letters: str) -> bool:
    """Las letras son una palabra base, repetida o dos pegadas: adminadmin, ecovisionmedellin."""
    if letters in _BASE_WORDS:
        return True
    for size in range(2, len(letters) // 2 + 1):  # repetición de un trozo
        if len(letters) % size == 0 and letters[:size] * (len(letters) // size) == letters:
            return letters[:size] in _BASE_WORDS or size <= 3
    return any(
        letters[:i] in _BASE_WORDS and letters[i:] in _BASE_WORDS
        for i in range(2, len(letters) - 1)
    )


def is_common_password(password: str) -> bool:
    text = _normalize(password)
    if len(set(text)) <= 3:  # aaaaaaaaaaaa, abababababab, 121212121212
        return True
    compact = re.sub(r"[\s\-_.]", "", text)
    if _is_sequence(compact):
        return True
    words = _LETTERS.findall(text)
    if not words:
        return False  # solo números o símbolos: ya cubiertos por secuencias y repeticiones
    letters = "".join(words)
    # Palabra común con relleno de números o símbolos: Medellin2026!, Colombia123456...
    return len(words) <= 2 and _made_of_base_words(letters)
