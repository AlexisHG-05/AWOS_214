# Guía Rápida para la Defensa Técnica (Revisión Presencial)

Este documento explica en palabras sencillas cada componente del proyecto para que cualquier integrante del equipo pueda defenderlo con seguridad ante el profesor.

---

## 1. ¿Por qué Python + scikit-learn + Streamlit?
- **Requisito del proyecto:** Todo debe ejecutarse **100% de forma local** con librerías libres en Python (sin APIs comerciales ni bots en la nube).
- **Claridad y mantenibilidad:** `scikit-learn` permite comparar varios algoritmos en pocas líneas usando exactamente la misma matriz TF-IDF y la misma partición de datos. **Streamlit** permite crear una interfaz de chat profesional sin necesidad de escribir HTML/CSS/JS por separado.

---

## 2. ¿Cómo funciona el preprocesamiento (`preprocesamiento.py`)?
Antes de vectorizar cualquier pregunta, pasamos el texto por `limpiar_texto()`:
1. **Minúsculas:** `"UPQ"` y `"upq"` pasan a ser la misma palabra.
2. **Eliminación de acentos (`NFKD`):** Si un alumno escribe *"ubicacion"* o *"estadias"* sin tilde, coincide exactamente con *"ubicación"* y *"estadías"*.
3. **Eliminación de signos de puntuación:** Quitamos `¿ ? ¡ ! , .` para que no generen ruido.
4. **Eliminación de stopwords funcionales e interrogativas genéricas:** Quitamos artículos, preposiciones y palabras interrogativas genéricas (*"de"*, *"la"*, *"el"*, *"cual"*, *"como"*, *"que"*). Esto evita que una pregunta ajena a la universidad como *"¿cuál es la receta del pozole?"* coincida por la palabra *"cuál"*, concentrando el vector TF-IDF exclusivamente en conceptos de la UPQ (*"becas"*, *"estadias"*, *"sii"*, *"carreras"*).
5. **Módulo compartido:** Tanto `modelo_upq.ipynb` como `app.py` importan exactamente la misma función `limpiar_texto()`, evitando diferencias entre entrenamiento y uso real.

---

## 3. ¿Qué es TF-IDF y por qué usamos bigramas `(1, 2)`?
- **TF (Frecuencia del Término):** Mide cuántas veces aparece una palabra en la pregunta actual.
- **IDF (Frecuencia Inversa de Documento):** Penaliza palabras que aparecen en casi todas las categorías (por ejemplo, `"upq"` o `"universidad"`) y le da mayor peso a palabras clave específicas (por ejemplo, `"becas"`, `"estadias"`, `"mecatronica"`, `"sii"`).
- **Bigramas `ngram_range=(1, 2)`:** Además de palabras sueltas (unigramas), considera pares consecutivos como `"servicios escolares"`, `"nuevo ingreso"` o `"alta direccion"`, mejorando la precisión cuando una palabra sola es ambigua.

---

## 4. ¿Por qué dividimos Train/Test antes de vectorizar?
- Dividimos **80% entrenamiento / 20% prueba** usando `stratify=y` para que todas las intenciones tengan exactamente la misma proporción en ambos conjuntos.
- Ajustamos el vectorizador (`fit_transform`) **únicamente** sobre `X_train` y aplicamos `transform` sobre `X_test`.
- Si ajustáramos TF-IDF con todo el dataset antes de dividir, habría **fuga de datos (*data leakage*)**: el vocabulario y los pesos IDF conocerían palabras del examen final (`X_test`), inflando artificialmente las métricas.

---

## 5. Comparativa de los algoritmos supervisados
1. **Regresión Logística (`LogisticRegression`):**
   - Modelo lineal probabilístico que usa la función *softmax* para asignar una probabilidad a cada una de las 15 intenciones.
   - **Ventaja clave:** Sus probabilidades (`predict_proba`) están bien calibradas de forma nativa, lo cual es fundamental para el umbral de *fallback*.
2. **SVM Lineal (`SVC(kernel='linear')`):**
   - Busca el hiperplano con el **margen máximo** de separación entre clases en el espacio TF-IDF de alta dimensión. Funciona muy bien en texto, aunque necesita calibración interna (Platt scaling) para estimar probabilidades.
3. **Naive Bayes Multinomial (`MultinomialNB`):**
   - Modelo generativo clásico basado en el teorema de Bayes asumiendo independencia condicional entre palabras. Es muy rápido como línea base, aunque suele ser ligeramente menos preciso cuando hay frases compuestas correlacionadas.
4. **KNN (`KNeighborsClassifier` con métrica coseno):**
   - Clasifica buscando las `k=5` preguntas más cercanas según la similitud coseno. Su probabilidad es discreta (múltiplos de `1/5 = 0.20`), por lo que es menos fino para el *fallback*.

---

## 6. ¿Qué significan las métricas de evaluación?
- **Accuracy:** Porcentaje total de preguntas clasificadas correctamente. (Útil aquí porque el dataset está balanceado con 35 ejemplos por clase, 525 en total).
- **Precision:** De todas las veces que el modelo predijo una intención (ej. `becas`), ¿qué porcentaje realmente era `becas`? Mide qué tanto evita falsos positivos.
- **Recall:** De todas las preguntas reales de `becas`, ¿qué porcentaje logró detectar el modelo? Mide qué tanto evita falsos negativos.
- **F1-Score Macro:** Media armónica entre *Precision* y *Recall*, promediada por igual entre todas las clases. Es la métrica más justa para comparar modelos multiclase.
- **Matriz de Confusión:** Tabla donde la diagonal principal muestra los aciertos y las celdas fuera de la diagonal revelan exactamente qué intenciones se confunden entre sí.

---

## 7. ¿Cómo funciona el *Fallback* con umbral de confianza?
- Un clasificador cerrado siempre elige la categoría con mayor puntaje, incluso si el usuario pregunta *"¿cómo hago unos chilaquiles?"*.
- Además, como `TfidfVectorizer` normaliza los vectores con norma L2, una frase fuera de dominio con una sola palabra conocida (por ejemplo *"cuesta"* en *"¿cuánto cuesta un boleto para el cine?"*) recibiría una probabilidad artificialmente alta.
- Por eso calculamos la **confianza efectiva**: `max(predict_proba) * cobertura_vocabulario`, donde `cobertura_vocabulario` es la fracción de palabras de la consulta que sí existen en el vocabulario oficial de la UPQ.
- Con 15 categorías y esta corrección, en el notebook calibramos el umbral en **0.22**: las consultas fuera de dominio obtienen entre `0.00` y `0.188`, mientras que las preguntas válidas de la UPQ promedian `0.589`.
- En `app.py`, si `confianza_efectiva < umbral` (o si la entrada queda vacía al limpiarse), el chatbot **no inventa ni adivina**: responde amablemente que no reconoció la consulta y sugiere los temas oficiales que sí atiende.
