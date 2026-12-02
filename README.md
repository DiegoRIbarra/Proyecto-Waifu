# Asistente virtual UPV

Aplicación local de chat con RAG sobre `base-conocimiento/`, selector de modelos locales de Ollama y dos asistentes LivLiv animadas: **Victoria** (asesora académica) e **Itzel** (guía estudiantil). La respuesta se muestra con formato en el chat y se reproduce con Edge TTS, con entonación expresiva y sincronización labial del reproductor LivLiv.

El reporte de trabajo del proyecto está en [`Reporte_Asistente_Virtual_UPV.pdf`](Reporte_Asistente_Virtual_UPV.pdf).

## Asistentes

| Asistente | Rol | Voz predeterminada | Personalidad | Color |
|---|---|---|---|---|
| **Victoria** (`1115-589296.livliv`) | Asesora académica: trámites, posgrado y orientación académica | `es-US-PalomaNeural` (español latino), velocidad -4 %, tono -2 Hz | Tranquila, profesional y cálida | Guinda `#8a1c3c` |
| **Itzel** (`1115-e17e07.livliv`) | Guía estudiantil: vida en el campus, becas y servicios | `es-CO-SalomeNeural` (Colombia), velocidad +4 %, tono +10 Hz | Enérgica y cercana, como una compañera de semestres avanzados | Morado `#6b3fa0` |

Cada asistente tiene nombre, rol, saludo, color de acento y personalidad en `backend/config.json`. La personalidad se añade al prompt del sistema y no se envía al navegador. Desde **Ajustes** se puede cambiar la voz de cada asistente entre las opciones de `voice_options`; la elección se guarda en el navegador.

## Formato de las respuestas

Los modelos locales suelen responder con Markdown irregular (viñetas con `*`, negritas sin cerrar, encabezados `#`). Antes, el chat mostraba esos asteriscos y la voz los leía. Ahora:

1. El prompt incluye reglas de formato (`format_prompt` en `config.json`): párrafos cortos, viñetas con `- `, negritas solo para datos clave, sin tablas, encabezados ni emojis.
2. `backend/formatting.py` normaliza la respuesta: convierte `*`, `•` y `+` en viñetas `- `, los encabezados en negritas, las listas `1)` en `1.`, y elimina asteriscos sueltos.
3. El frontend (`frontend/src/markdown.js`) dibuja negritas, listas, enlaces y tablas con nodos del DOM, sin `innerHTML`.
4. Para la voz se genera `speech_text`: texto plano en el que `$2,600.00 MXN` se lee «2600 pesos», `siisu.upvictoria.edu.mx` se lee «siisu punto upvictoria punto edu punto mx», los correos se leen con «arroba» y se omiten el encabezado de las tablas y los emojis.

## Entonación expresiva (opcional)

Edge TTS no admite estilos emocionales con SSML personalizado, pero sí velocidad, tono y volumen por fragmento. `backend/prosody.py` divide la respuesta en oraciones, detecta su intención y ajusta la prosodia:

| Tono | Cuándo | Ajuste | Gesto del avatar |
|---|---|---|---|
| Pregunta | Termina en «?» | Tono más alto | Inclina la cabeza |
| Entusiasmo | «¡…!», «Hola», «Claro», «Con gusto» | Más rápida y aguda | Pequeño salto y sonrisa |
| Énfasis | «Importante», «Recuerda», «Requisito» | Más lenta y con más volumen | Asiente |
| Empatía | «Lo siento», «No encontré», «No puedo» | Más lenta y grave | Sonrisa leve |
| Dato | Costos, cantidades, años | Más lenta para entender cifras | Asiente |

El navegador pide el plan a `/api/speech/plan`, solicita el audio de todos los fragmentos en paralelo y los reproduce en orden. La opción se apaga en **Ajustes → Entonación expresiva**; también se puede desactivar la lectura automática y usar el botón **Escuchar** de cada mensaje.

## Requisitos

- Python 3.10 o posterior.
- Node.js 20 o posterior.
- [Ollama](https://ollama.com/) con un modelo descargado.
- Navegador moderno con WebGL2; el dictado requiere la Web Speech API.
- Conexión a internet para Edge TTS. El texto de la respuesta se envía al servicio de voz de Microsoft. El reconocimiento de voz también puede depender de un servicio del navegador.

## Ejecutar en desarrollo

En una terminal desde la raíz del proyecto:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn backend.app:app --reload
```

En otra terminal:

```powershell
Set-Location frontend
npm install
npm run dev
```

Abre `http://127.0.0.1:5173`. Ollama debe estar activo en `http://127.0.0.1:11434`; el modelo predeterminado es `llama3.1:latest`. Si aún no lo tienes, descárgalo con `ollama pull llama3.1`. Puedes elegir cualquier modelo instalado en la barra superior.

## Ejecutar el frontend compilado

```powershell
Set-Location frontend
npm install
npm run build
Set-Location ..
python -m uvicorn backend.app:app
```

Abre `http://127.0.0.1:8000`.

## Configuración

Edita [`backend/config.json`](backend/config.json) para cambiar el prompt del sistema, las reglas de formato, la dirección de Ollama, el modelo predeterminado, la cantidad de fragmentos RAG, las asistentes (nombre, rol, saludo, personalidad, color y voz) o la lista de voces permitidas (`voice_options`). `voice_rate` y `voice_pitch` usan el formato de Edge TTS (`+4%`, `-2Hz`). El tema, el modelo, la asistente, la voz y las opciones de lectura se guardan en el navegador.

El índice RAG carga automáticamente documentos Markdown y JSON de `base-conocimiento/` al iniciar el backend. Divide documentos en fragmentos y los ordena con BM25; las respuestas muestran los archivos recuperados como fuentes. Para que los cambios en la base se reflejen, reinicia el backend.

## Guardrails

El backend aplica reglas antes de llamar a Ollama: limita las respuestas a información recuperada de la UPV y apoyo educativo, rechaza patrones conocidos de solicitudes dañinas, ilegales, de datos personales, acoso y extracción de instrucciones, y deriva menciones de suicidio al Departamento de Psicología de la UPV o a servicios de emergencia locales. `/api/speech` y `/api/speech/plan` también bloquean textos que coincidan con esas reglas. Las respuestas que genera el propio `/api/chat` (y los saludos de `config.json`) quedan aprobadas temporalmente para la voz, de modo que una respuesta legítima pero corta, como «¡Con gusto!», ya no se rechaza al leerla. El modelo recibe solo el mensaje actual; no se acepta historial enviado por el navegador.

Estos filtros deterministas reducen el mal uso común, pero los patrones de texto no pueden reconocer todas las paráfrasis ni reemplazan moderación humana o autenticación. Mantén el servicio limitado a uso local; antes de exponerlo en una red, añade autenticación, límites de solicitudes y una capa de moderación mantenida.

Los paquetes `.livliv` se sirven sin modificación para conservar sus metadatos de autoría, marca y licencia. Revisa los términos incluidos en cada paquete antes de redistribuir o usar comercialmente los modelos.

## Interfaz

- Paleta de la UPV (guinda y morado) en temas oscuro y claro, con fuente Plus Jakarta Sans (sin internet se usa Segoe UI).
- Selector visible de asistente con nombre y rol; el color de acento de toda la interfaz cambia con la asistente.
- Bienvenida con el saludo de la asistente y tarjetas de sugerencia con ícono que envían la pregunta directamente.
- Íconos SVG propios en lugar de emojis, para que se vean igual en cualquier sistema.
- Indicador animado mientras se consulta la base de conocimiento.
- Mensajes con nombre, hora, formato (negritas, listas, tablas y enlaces) y botones **Escuchar** y **Copiar**.
- Indicador «Victoria está hablando» con botón **Detener** (también con la tecla Esc). Al empezar a dictar, la asistente se calla para que el micrófono no la capte.
- Ajustes reorganizados: asistente, voz, entonación expresiva, lectura automática, botón **Probar voz**, tema y modelo.
- Textos de mayor tamaño, foco visible para teclado, soporte de `prefers-reduced-motion` y diseño adaptado a celular, con la caja de texto fija abajo.

## Pruebas

Desde la raíz del repositorio:

```powershell
python -m unittest discover -s backend/tests
```

Hay 43 pruebas: API, guardrails, RAG, formato de respuestas (`test_formatting.py`) y entonación (`test_prosody.py`).