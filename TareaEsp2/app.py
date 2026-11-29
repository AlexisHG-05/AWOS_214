import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import streamlit as st

from preprocesamiento import limpiar_texto, cobertura_vocabulario

RUTA_BASE = Path(__file__).resolve().parent

NOMBRES_AMIGABLES = {
    "ubicacion_contacto": "Ubicación y Contacto",
    "oferta_educativa": "Oferta Educativa (Carreras)",
    "admision_registro": "Admisión y Registro",
    "costos_pagos": "Costos y Pagos",
    "posgrados": "Posgrados y Maestrías",
    "modelo_cuatrimestral": "Modelo Educativo Cuatrimestral",
    "servicios_escolares_sii": "Servicios Escolares y SII",
    "horarios_calendario": "Horarios y Calendario",
    "estancias_estadias": "Estancias y Estadías",
    "titulacion": "Titulación",
    "becas": "Becas y Apoyos",
    "idioma_ingles": "Idioma Inglés",
    "instalaciones_biblioteca": "Instalaciones y Biblioteca",
    "saludo": "Saludo",
    "despedida": "Despedida",
}

MENSAJE_FALLBACK = (
    "Lo siento, no logré identificar con suficiente seguridad tu pregunta o el tema "
    "no forma parte de la información oficial de la **UPQ** que manejo.\n\n"
    "Puedo ayudarte con dudas sobre:\n"
    "- Carreras (ingenierías y licenciaturas) y posgrados\n"
    "- Admisión, registro, costos y pagos\n"
    "- Servicios Escolares, SII, horarios y calendario\n"
    "- Estancias, estadías, titulación, becas, inglés e instalaciones\n"
    "- Ubicación y medios de contacto oficial\n\n"
    "¿Podrías reformular tu pregunta con más detalle?"
)


@st.cache_resource
def cargar_artefactos():
    """Carga una sola vez el modelo, el vectorizador, la configuración y las respuestas."""
    modelo = joblib.load(RUTA_BASE / "modelo.pkl")
    vectorizador = joblib.load(RUTA_BASE / "vectorizador.pkl")

    with open(RUTA_BASE / "config_modelo.json", "r", encoding="utf-8") as f:
        config = json.load(f)

    df = pd.read_csv(RUTA_BASE / "corpus_upq.csv", encoding="utf-8")
    mapa_respuestas = df.groupby("intencion")["respuesta_oficial"].first().to_dict()

    return modelo, vectorizador, config, mapa_respuestas


def predecir_respuesta(pregunta: str, umbral: float, modelo, vectorizador, mapa_respuestas):
    """Clasifica la pregunta del usuario y aplica la lógica de fallback."""
    texto_limpio = limpiar_texto(pregunta)

    # Si tras limpiar el texto no quedan palabras válidas, activamos fallback
    if not texto_limpio:
        return {
            "es_fallback": True,
            "intencion": "fallback",
            "confianza": 0.0,
            "prob_modelo": 0.0,
            "cobertura": 0.0,
            "texto_limpio": texto_limpio,
            "top_3": [],
            "respuesta": MENSAJE_FALLBACK,
        }

    cobertura = cobertura_vocabulario(texto_limpio, vectorizador.vocabulary_)
    vector = vectorizador.transform([texto_limpio])
    probabilidades = modelo.predict_proba(vector)[0]
    clases = modelo.classes_

    indices_ordenados = np.argsort(probabilidades)[::-1]
    idx_mejor = int(indices_ordenados[0])
    prob_modelo = float(probabilidades[idx_mejor])
    confianza = prob_modelo * cobertura
    intencion = str(clases[idx_mejor])

    top_3 = [
        (str(clases[i]), float(probabilidades[i]))
        for i in indices_ordenados[:3]
    ]

    if confianza < umbral:
        return {
            "es_fallback": True,
            "intencion": "fallback",
            "confianza": confianza,
            "prob_modelo": prob_modelo,
            "cobertura": cobertura,
            "texto_limpio": texto_limpio,
            "top_3": top_3,
            "respuesta": MENSAJE_FALLBACK,
        }

    return {
        "es_fallback": False,
        "intencion": intencion,
        "confianza": confianza,
        "prob_modelo": prob_modelo,
        "cobertura": cobertura,
        "texto_limpio": texto_limpio,
        "top_3": top_3,
        "respuesta": mapa_respuestas[intencion],
    }


def mostrar_diagnostico_ml(meta: dict) -> None:
    """Muestra los detalles técnicos de la predicción del modelo en un expander."""
    etiqueta = (
        "Fallback (no reconocida)"
        if meta["es_fallback"]
        else NOMBRES_AMIGABLES.get(meta["intencion"], meta["intencion"])
    )
    with st.expander(f"🔍 Diagnóstico ML: {etiqueta} (Confianza efectiva: {meta['confianza']:.1%})"):
        st.write(
            f"**Texto preprocesado:** `{meta['texto_limpio'] or '(vacío)'}`  \n"
            f"**Probabilidad modelo:** `{meta.get('prob_modelo', 0.0):.1%}` | "
            f"**Cobertura vocabulario UPQ:** `{meta.get('cobertura', 0.0):.0%}`"
        )
        if meta["top_3"]:
            st.write("**Top 3 intenciones probables:**")
            for intent_c, prob_c in meta["top_3"]:
                nombre_c = NOMBRES_AMIGABLES.get(intent_c, intent_c)
                st.progress(min(max(prob_c, 0.0), 1.0), text=f"{nombre_c}: {prob_c:.1%}")


def main():
    st.set_page_config(
        page_title="Chatbot Oficial UPQ",
        page_icon="🎓",
        layout="centered",
    )

    try:
        modelo, vectorizador, config, mapa_respuestas = cargar_artefactos()
    except FileNotFoundError as exc:
        st.error(
            f"No se encontraron los archivos del modelo ({exc}). "
            "Ejecuta primero el notebook `modelo_upq.ipynb` para generar `modelo.pkl`, "
            "`vectorizador.pkl` y `config_modelo.json`."
        )
        st.stop()

    st.title("🎓 Asistente Virtual UPQ")
    st.caption(
        "Sistema local de recuperación de información oficial de la **Universidad Politécnica de Querétaro** "
        "mediante **TF-IDF + Aprendizaje Supervisado**."
    )

    # Barra lateral de configuración y pruebas rápidas
    with st.sidebar:
        st.header("⚙️ Panel del Modelo")
        st.markdown(f"**Algoritmo:** `{config['modelo_seleccionado']}`")
        st.markdown(
            f"**F1-Score Macro (Test):** `{config['metricas_test']['f1_macro']:.2%}`  \n"
            f"**Accuracy (Test):** `{config['metricas_test']['accuracy']:.2%}`"
        )
        st.markdown(f"**Categorías entrenadas:** `{config['num_intenciones']}`")

        umbral = st.slider(
            "Umbral de confianza (Fallback)",
            min_value=0.05,
            max_value=0.80,
            value=float(config.get("umbral_confianza", 0.25)),
            step=0.01,
            help="Si la probabilidad máxima predicha es menor a este umbral, el chatbot responde con el mensaje de fallback.",
        )

        mostrar_detalle = st.checkbox("Mostrar diagnóstico técnico (ML)", value=True)

        st.divider()
        st.subheader("💡 Preguntas de ejemplo")
        ejemplos = [
            "¿Qué carreras ofrece la UPQ?",
            "¿Dónde está ubicada la UPQ?",
            "¿Cómo tramito mis estadías?",
            "¿Hay becas disponibles?",
            "¿Cuál es la receta de los chilaquiles?",
        ]
        for ej in ejemplos:
            if st.button(ej, use_container_width=True):
                st.session_state["pregunta_rapida"] = ej

        st.divider()
        if st.button("🗑️ Limpiar conversación", use_container_width=True):
            st.session_state["mensajes"] = []
            st.rerun()

    # Inicializar historial de chat
    if "mensajes" not in st.session_state:
        st.session_state["mensajes"] = [
            {
                "role": "assistant",
                "content": (
                    "¡Hola! Soy el asistente informativo de la **UPQ**. "
                    "Escríbeme tu pregunta sobre carreras, admisión, SII, becas, estadías, "
                    "titulación, posgrados o ubicación."
                ),
                "meta": None,
            }
        ]

    # Renderizar historial previo
    for msg in st.session_state["mensajes"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if mostrar_detalle and msg.get("meta"):
                mostrar_diagnostico_ml(msg["meta"])

    # Capturar entrada desde botón rápido o caja de chat
    entrada_usuario = st.chat_input("Escribe tu pregunta sobre la UPQ...")
    if "pregunta_rapida" in st.session_state:
        entrada_usuario = st.session_state.pop("pregunta_rapida")

    if entrada_usuario:
        st.session_state["mensajes"].append({"role": "user", "content": entrada_usuario, "meta": None})
        with st.chat_message("user"):
            st.markdown(entrada_usuario)

        resultado = predecir_respuesta(
            entrada_usuario, umbral, modelo, vectorizador, mapa_respuestas
        )

        with st.chat_message("assistant"):
            st.markdown(resultado["respuesta"])
            if mostrar_detalle:
                mostrar_diagnostico_ml(resultado)

        st.session_state["mensajes"].append(
            {"role": "assistant", "content": resultado["respuesta"], "meta": resultado}
        )


if __name__ == "__main__":
    main()
