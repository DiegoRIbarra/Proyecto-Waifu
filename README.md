<p align="center">
  <img src="docs/polichat-banner.svg" alt="PoliChat, asistente institucional de la Universidad Politécnica de Victoria" width="100%" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Proyecto-En%20desarrollo-8a1c3c?style=for-the-badge" alt="Proyecto en desarrollo" />
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.10 o superior" />
  <img src="https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="Backend FastAPI" />
  <img src="https://img.shields.io/badge/RAG-BM25-6b3fa0?style=for-the-badge" alt="Recuperación RAG con BM25" />
  <img src="https://img.shields.io/badge/Ollama-Modelos%20locales-111111?style=for-the-badge&logo=ollama&logoColor=white" alt="Modelos locales con Ollama" />
</p>

<p align="center">
  <strong>Orientación institucional, conocimiento local y búsqueda web enfocada en la UPV.</strong><br />
  <a href="#inicio-rapido">Instalar</a> ·
  <a href="#funcionalidades">Funcionalidades</a> ·
  <a href="#arquitectura">Arquitectura</a> ·
  <a href="#configurar-la-busqueda-web">Búsqueda web</a> ·
  <a href="#pruebas">Pruebas</a>
</p>

---

## PoliChat

PoliChat es un asistente local para orientar a la comunidad de la **Universidad Politécnica de Victoria (UPV)**. Responde sobre información institucional respaldada por la base de conocimiento y puede complementar datos dinámicos con búsqueda web. No es un tutor ni un asistente general: deriva o rechaza solicitudes académicas y consultas ajenas a la UPV.

> También puedes consultar el [reporte del proyecto](Reporte_Asistente_Virtual_UPV.pdf).

## Funcionalidades

- **RAG institucional:** recupera documentos Markdown y JSON de `base-conocimiento/` con BM25.
- **Búsqueda web opcional:** Firecrawl consulta web y noticias; una búsqueda social secundaria intenta encontrar publicaciones públicas indexadas de Facebook.
- **Filtro de intención:** verifica que una búsqueda web sea realmente pertinente a la UPV; una mención incidental no basta.
- **Conversación:** cada chat nuevo empieza con el saludo propio del asistente seleccionado. Cambiar de asistente antes de enviar el primer mensaje actualiza y reproduce su saludo; abrir un chat guardado restaura el saludo y el asistente sin volver a reproducirlo.
- **Orientación sobre carreras:** ante una pregunta explícita sobre estudiar en la UPV, puede ofrecer una orientación condicional usando sus programas oficiales y preguntar qué área interesa; no hace recomendaciones universales ni tutorías.
- **Dos asistentes:** Victoria, asesora académica; e Itzel, guía estudiantil. Sus avatares usan los paquetes LivLiv incluidos.
- **Voz:** Edge TTS, transcripción por voz cuando el navegador la soporta, entonación expresiva opcional y controles para escuchar, copiar o detener respuestas.
- **Modelos locales:** selecciona cualquier modelo disponible en Ollama desde la interfaz.
- **Interfaz accesible y adaptable:** temas claro/oscuro, soporte para teclado, diseño móvil y preferencia de movimiento reducido.

## Flujo de consulta

1. El backend aplica las reglas de seguridad y responde directamente a saludos simples; el resto de mensajes se evalúa dentro del alcance institucional.
2. Busca contexto local en la base RAG.
3. Si falta contexto o se pregunta por información dinámica, un filtro local confirma que el tema corresponde a la UPV.
4. Si aplica, Firecrawl complementa la información; el modelo recibe el contexto pertinente para responder.

Las fuentes locales se presentan como **«Documentación local y oficial de la UPV»**. Los resultados web útiles muestran sus enlaces en la interfaz.

## Arquitectura

El diagrama resume cómo se conectan la interfaz, el backend y los servicios locales y externos. Firecrawl y Edge TTS requieren conexión a internet; la búsqueda web es opcional.

<p align="center">
  <img src="docs/polichat-architecture.svg" alt="Diagrama de arquitectura de PoliChat: interfaz web y avatares LivLiv conectados al backend FastAPI, la base RAG y el historial en memoria; Ollama se ejecuta localmente y Firecrawl y Edge TTS son servicios externos opcionales." width="100%" />
</p>

## Asistentes

| Asistente | Enfoque | Voz predeterminada |
|---|---|---|
| **Victoria** | Trámites, posgrado y orientación académica institucional; tono profesional, sereno y respuestas ordenadas | `es-US-PalomaNeural` |
| **Itzel** | Vida universitaria, becas y servicios; tono cercano, animado y lenguaje más conversacional | `es-CO-SalomeNeural` |

La personalidad influye en el tono, el vocabulario y la forma de organizar las respuestas generadas. Los hechos, las fuentes y los límites institucionales son los mismos para ambas asistentes. Nombres, saludos, personalidades, colores y voces se configuran en [`backend/config.json`](backend/config.json). La voz y otras preferencias elegidas se guardan en el navegador.

## Requisitos

- Windows, macOS o Linux.
- Python 3.10 o posterior y Node.js 20 o posterior.
- [Ollama](https://ollama.com/) en ejecución y al menos un modelo descargado.
- Navegador moderno con WebGL2 para los avatares. El dictado depende del soporte Web Speech API del navegador.
- Conexión a internet para Edge TTS. El texto de las respuestas de voz se envía al servicio de Microsoft.
- **Opcional:** Docker y una instancia de Firecrawl autoalojada para activar la búsqueda web.

## Inicio rápido

### 1. Instalar dependencias de Python y arrancar el backend

Desde la raíz del repositorio, en PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
ollama pull llama3.1
python -m uvicorn backend.app:app --reload
```

Ollama debe estar disponible en `http://127.0.0.1:11434`. El modelo predeterminado es `llama3.1:latest`; puedes seleccionar cualquier modelo instalado en la aplicación.

### 2. Arrancar el frontend

En otra terminal:

```powershell
Set-Location frontend
npm ci
npm run dev
```

Abre **http://127.0.0.1:5173**.

### Compilar y servir la aplicación

```powershell
Set-Location frontend
npm ci
npm run build
Set-Location ..
python -m uvicorn backend.app:app
```

Abre **http://127.0.0.1:8000**.

## Configurar la búsqueda web

La búsqueda web es opcional: el backend sigue respondiendo con contexto local cuando Firecrawl no está configurado. Para habilitarla, inicia Firecrawl siguiendo su [guía de autoalojamiento](https://docs.firecrawl.dev/contributing/self-host). PoliChat espera por defecto su API en `http://127.0.0.1:3002/v2`.

Si tu instancia usa otra dirección, define `FIRECRAWL_BASE_URL`. Si requiere autenticación, configura `FIRECRAWL_API_KEY` en la misma terminal desde la que arrancas el backend:

```powershell
$env:FIRECRAWL_BASE_URL = "http://127.0.0.1:3002/v2"
$env:FIRECRAWL_API_KEY = "tu-clave"
python -m uvicorn backend.app:app --reload
```

No escribas claves en `config.json` ni las subas al repositorio. La búsqueda de Facebook solo puede devolver contenido público que Firecrawl encuentre e indexe; no se sortean inicios de sesión, controles de acceso ni muros de pago. Si falla la búsqueda social, los resultados principales de web/noticias se conservan.

## Historial, guardrails y privacidad

- **Historial:** disponible desde el botón **Historial**. Cada conversación muestra el nombre y color del asistente que respondió más recientemente; al reabrirla, se restaura ese asistente y sus mensajes. Los turnos recientes también dan contexto a las preguntas de seguimiento. El historial vive solo en la memoria del backend: expira tras 30 minutos sin actividad, conserva como máximo 8 mensajes y 6.000 caracteres por conversación, y admite hasta 128 conversaciones activas. Se pierde al reiniciar el backend.
- **Alcance:** responde sobre la UPV. Los rechazos para temas ajenos no mencionan tutorías; los pedidos de resolver tareas y las consultas de tutoría reciben una respuesta específica.
- **Protección:** se bloquean patrones de daño, solicitudes ilegales, extracción de instrucciones, acoso y obtención de datos personales. Las menciones de autolesión reciben una derivación a apoyo humano.
- **Datos de conversación:** el navegador envía un identificador opaco; el historial se conserva en memoria y no se acepta texto de historial arbitrario desde el cliente.
- **Uso local:** no expongas el servidor en una red sin añadir autenticación, límites de solicitudes y controles de moderación adecuados.

Los archivos `.livliv` se sirven sin modificar para conservar sus metadatos. Consulta los términos incluidos con cada paquete antes de redistribuirlo o utilizarlo comercialmente.

## Interfaz y voz

Las respuestas se normalizan antes de mostrarse y se renderizan con nodos del DOM. El texto enviado a voz se prepara por separado para leer mejor cantidades, dominios y correos. La entonación expresiva puede ajustar velocidad, tono y volumen según el contenido de cada fragmento; se configura en **Ajustes**. También puedes desactivar la lectura automática y usar **Escuchar** en una respuesta.

## Pruebas

Desde la raíz del repositorio:

```powershell
python -m unittest discover -s backend/tests
```

Para validar el frontend:

```powershell
Set-Location frontend
npm run build
```

La suite backend cubre API, guardrails, clasificación de intención, RAG, búsqueda web, formato y prosodia.

## Estructura

```text
backend/             API FastAPI, RAG, guardrails, clasificación y búsqueda web
base-conocimiento/   Documentación institucional y oferta educativa
docs/                Recursos visuales del README
frontend/            Interfaz Vite, chat, ajustes, voz y avatares
modelos-livliv/      Paquetes de los avatares
requirements.txt     Dependencias Python
```

## Reporte

Consulta el [reporte técnico de PoliChat en PDF](Reporte_Asistente_Virtual_UPV.pdf) o su [fuente LaTeX](Reporte_Asistente_Virtual_UPV_LaTeX/reporte.tex).