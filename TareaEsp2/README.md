# 🎓 Chatbot Informativo Oficial de la UPQ (Aprendizaje Supervisado Local)

Sistema local de recuperación y clasificación de texto basado en **Aprendizaje Supervisado** y **TF-IDF** para responder preguntas frecuentes sobre información oficial de la **Universidad Politécnica de Querétaro (UPQ)**, implementado al 100% en Python con librerías libres (`scikit-learn`, `pandas`, `numpy`, `streamlit`) y sin APIs ni servicios externos en la nube.

---

## 👥 Integrantes del Equipo
> *(Completa aquí los nombres completos y matrículas antes de entregar la liga en Classroom)*
- Integrante 1
- Integrante 2
- Integrante 3

---

## 📁 Estructura del Repositorio

```text
├── corpus_upq.csv          # Corpus etiquetado (525 preguntas, 15 intenciones, respuestas oficiales)
├── preprocesamiento.py     # Limpieza uniforme de texto (minúsculas, acentos, puntuación, stopwords) y cobertura
├── modelo_upq.ipynb        # Notebook documentado: EDA, TF-IDF, comparativa de 4 modelos, matrices, fallback y exportación
├── modelo.pkl              # Clasificador supervisado ganador exportado (Regresión Logística)
├── vectorizador.pkl        # Vectorizador TF-IDF entrenado exportado
├── config_modelo.json      # Metadatos del modelo (algoritmo, umbral de fallback y métricas de prueba)
├── app.py                  # Interfaz interactiva tipo chat en Streamlit con lógica de fallback
├── requirements.txt        # Dependencias del proyecto para replicar el entorno virtual
├── GUIA_DEFENSA.md         # Explicación técnica clara de apoyo para la revisión presencial
└── README.md               # Documentación e instrucciones de ejecución local
```

---

## ⚙️ Requisitos e Instalación Local

Se recomienda usar **Python 3.10 o superior**.

### 1. Clonar el repositorio y entrar a la carpeta
```bash
git clone <URL-DE-TU-REPOSITORIO>
cd <CARPETA-DEL-REPOSITORIO>
```

### 2. Crear y activar un entorno virtual

**En Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**En Windows (CMD):**
```cmd
python -m venv .venv
.venv\Scripts\activate.bat
```

**En Linux / macOS:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Instalar las dependencias
```bash
pip install -r requirements.txt
```

---

## 🚀 Cómo Ejecutar el Entrenamiento y la Interfaz

### Paso 1: Ejecutar el entrenamiento y evaluación (`modelo_upq.ipynb`)
*(Nota: El repositorio ya incluye `modelo.pkl`, `vectorizador.pkl` y `config_modelo.json` pregenerados, pero puedes reproducir todo el proceso cuando lo desees).*

Opción A — Abrir en Jupyter Notebook / JupyterLab o VS Code y ejecutar todas las celdas:
```bash
jupyter notebook modelo_upq.ipynb
```

Opción B — Ejecutar el notebook completo desde terminal:
```bash
jupyter nbconvert --to notebook --execute --inplace modelo_upq.ipynb
```

Al finalizar, se generarán/actualizarán los archivos `modelo.pkl`, `vectorizador.pkl` y `config_modelo.json`.

### Paso 2: Levantar la aplicación de chat (`app.py`)
```bash
streamlit run app.py
```
Esto abrirá automáticamente la interfaz web local en tu navegador (por defecto en `http://localhost:8501`).

---

## 🧠 Arquitectura y Resumen Técnico

### 1. Corpus de Datos (`corpus_upq.csv`)
- **Total de ejemplos:** 525 preguntas únicas.
- **Categorías / Intenciones:** 15 categorías (35 variantes por categoría, dataset completamente balanceado).
- **Columnas:** `texto`, `intencion`, `respuesta_oficial`.
- **Temas cubiertos:** Ubicación y contacto, oferta educativa (ingenierías y licenciaturas), admisión y registro, costos y pagos, posgrados, modelo educativo cuatrimestral, Servicios Escolares y SII, horarios y calendario, estancias y estadías, titulación, becas, idioma inglés, instalaciones y biblioteca, saludo y despedida.

### 2. Preprocesamiento y Vectorización (`preprocesamiento.py` + `TfidfVectorizer`)
- Conversión a minúsculas, eliminación de acentos (`NFKD`), limpieza de puntuación y filtrado de *stopwords* funcionales/interrogativas genéricas en español.
- Partición estratificada **80% entrenamiento (420) / 20% prueba (105)** antes de ajustar TF-IDF para evitar fuga de datos (*data leakage*).
- Vectorización **TF-IDF** con unigramas y bigramas (`ngram_range=(1, 2)`, `sublinear_tf=True`).

### 3. Comparativa de Algoritmos Supervisados (Mismo Split 80/20 y 5-Fold CV)

| Algoritmo | Accuracy (Test) | Precision Macro | Recall Macro | F1-Score Macro (Test) | CV F1-Macro (Media ± Std) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Regresión Logística** | **0.9714** | **0.9800** | **0.9714** | **0.9720** | **0.9490 ± 0.0302** |
| Naive Bayes Multinomial | 0.9429 | 0.9519 | 0.9429 | 0.9442 | 0.9355 ± 0.0266 |
| SVM Lineal (Calibrada) | 0.9429 | 0.9516 | 0.9429 | 0.9427 | 0.9474 ± 0.0314 |
| KNN (Similitud Coseno) | 0.8476 | 0.8672 | 0.8476 | 0.8495 | 0.8565 ± 0.0325 |

**Modelo seleccionado:** **Regresión Logística** (`C=10.0`), al obtener el mayor **F1-Score Macro (97.20%)**, la mayor estabilidad en validación cruzada (**94.90%**) y probabilidades multiclase (*softmax*) calibradas de forma nativa.

### 4. Manejo de Casos No Reconocidos (*Fallback*)
Para evitar respuestas erróneas cuando una pregunta está fuera del dominio de la UPQ, se calcula la **confianza efectiva**:
```text
confianza_efectiva = max(predict_proba) * cobertura_vocabulario
```
Si `confianza_efectiva < 0.22` (umbral calibrado en el notebook y ajustable en la barra lateral de Streamlit) o si la consulta limpia queda vacía, el chatbot responde con un mensaje cortés de *fallback* indicando los temas oficiales que sí atiende.
