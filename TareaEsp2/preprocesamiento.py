"""
Módulo de preprocesamiento de texto para el chatbot informativo de la UPQ.

Se mantiene en un archivo separado para garantizar que el entrenamiento
(notebook .ipynb) y la inferencia en producción (app.py) apliquen
exactamente la misma limpieza de texto y evitar inconsistencias.
"""

import re
import unicodedata

# Palabras vacías (stopwords) funcionales e interrogativas genéricas en español.
# Al eliminarlas, los vectores TF-IDF se concentran en los conceptos clave de la UPQ
# (becas, estadias, carreras, sii, horarios, etc.) y evitan falsos positivos
# cuando una pregunta fuera de dominio comienza con "cual es...", "como..." o "que...".
STOPWORDS_ES = {
    "a", "acerca", "al", "algo", "algun", "alguna", "algunas", "alguno", "algunos",
    "ante", "como", "con", "cual", "cuales", "cuando", "cuanta", "cuantas",
    "cuanto", "cuantos", "de", "del", "dime", "donde", "e", "el", "ella",
    "ellas", "ello", "ellos", "en", "entre", "era", "es", "esa", "esas", "ese",
    "eso", "esos", "esta", "estaba", "estan", "estar", "estas", "este", "esto",
    "estos", "favor", "fue", "ha", "hacer", "han", "hay", "la", "las", "le", "les", "lo",
    "los", "me", "mi", "mis", "muy", "necesito", "nos", "o", "para", "pero",
    "por", "puedo", "puede", "pueden", "que", "quien", "quienes", "quiero",
    "saber", "se", "ser", "seria", "si", "sin", "sobre", "son", "su", "sus",
    "te", "tengo", "ti", "tiene", "tienen", "tu", "tus", "u", "un", "una",
    "unas", "uno", "unos", "y", "ya",
}


def limpiar_texto(texto: str, eliminar_stopwords: bool = True) -> str:
    """Normaliza una consulta de texto plano para vectorización TF-IDF.

    Pasos aplicados:
    1. Conversión a minúsculas.
    2. Eliminación de acentos/diacríticos (NFKD) para tolerar escritura sin tildes.
    3. Eliminación de signos de puntuación y caracteres especiales.
    4. Filtrado de palabras vacías en español.
    5. Normalización de espacios en blanco.
    """
    if not isinstance(texto, str):
        return ""

    # 1. Minúsculas
    texto = texto.lower().strip()

    # 2. Quitar acentos (á -> a, ü -> u, ñ -> n)
    texto_normalizado = unicodedata.normalize("NFKD", texto)
    texto_sin_acentos = "".join(
        c for c in texto_normalizado if not unicodedata.combining(c)
    )

    # 3. Conservar solo letras minúsculas, dígitos y espacios
    texto_limpio = re.sub(r"[^a-z0-9\s]", " ", texto_sin_acentos)

    # 4. Tokenizar y filtrar stopwords si está habilitado
    tokens = texto_limpio.split()
    if eliminar_stopwords:
        tokens = [t for t in tokens if t not in STOPWORDS_ES]

    # 5. Reconstruir cadena limpia
    return " ".join(tokens)


def cobertura_vocabulario(texto_limpio: str, vocabulario: dict) -> float:
    """Calcula qué proporción de palabras de la consulta existen en el vocabulario TF-IDF."""
    tokens = texto_limpio.split()
    if not tokens:
        return 0.0
    conocidos = sum(1 for t in tokens if t in vocabulario)
    return conocidos / len(tokens)
