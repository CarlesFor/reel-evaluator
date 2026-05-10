# Reel Evaluator

Herramienta para estimar el potencial de viralidad de reels y videos cortos `.mp4`. Incluye dashboard visual con Streamlit y CLI para automatizar analisis desde terminal.

## Que hace

- Extrae metadatos del video: duracion, FPS, resolucion y frames.
- Transcribe audio con Whisper, salvo que pases una transcripcion manual.
- Analiza senales visuales: movimiento, cortes, caras, sonrisas, texto en pantalla y OCR opcional.
- Calcula score de viralidad `0-100`, probabilidad simulada de recomendacion y alcance esperado.
- Puede usar OpenAI para generar un diagnostico critico con recomendaciones concretas.

## Requisitos

- Python 3.12 o superior.
- `ffmpeg` disponible en `PATH` para transcribir audio con Whisper.
- Opcional: Tesseract OCR para leer texto real en pantalla.
- Opcional: una API key de OpenAI para el analisis experto.

En Windows, si solo quieres usar una version empaquetada, descarga el ZIP desde Releases cuando exista una release publicada. No hace falta instalar Python para esa version.

## Instalacion rapida en Windows

Abre PowerShell dentro de la carpeta del proyecto y ejecuta:

```powershell
.\install.ps1
```

Esto crea `.venv`, instala dependencias y registra los comandos locales.

Para abrir el dashboard:

```powershell
.\run_dashboard.ps1
```

## Instalacion manual

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e .
```

En Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e .
```

## Uso

Dashboard:

```powershell
reel-evaluator-dashboard
```

CLI con analisis completo:

```powershell
reel-evaluator .\video.mp4 --caption "Caption del post"
```

Usar una transcripcion existente para evitar Whisper:

```powershell
reel-evaluator .\video.mp4 --transcript .\transcripcion.txt
```

Salida JSON:

```powershell
reel-evaluator .\video.mp4 --json
```

Analisis local sin OpenAI:

```powershell
reel-evaluator .\video.mp4 --no-ai
```

## OpenAI

Para activar el diagnostico experto con IA:

```powershell
$env:OPENAI_API_KEY="tu_api_key"
reel-evaluator .\video.mp4 --caption "Caption del post"
```

El modelo por defecto se puede cambiar con:

```powershell
reel-evaluator .\video.mp4 --ai-model "gpt-5.4"
```

## Build Windows

Instala dependencias de desarrollo:

```powershell
pip install -r requirements-dev.txt
```

Genera el ejecutable y ZIP:

```powershell
.\build_windows.ps1
```

El ZIP queda en:

```text
release/ReelEvaluator-Windows.zip
```

Ese archivo no se sube al repositorio. Se publica como asset en una GitHub Release.

## Tests

```powershell
python -m unittest
```

## Publicar en GitHub

Primera vez:

```powershell
git init
git add .
git commit -m "Initial release"
git branch -M main
git remote add origin https://github.com/TU_USUARIO/reel-evaluator.git
git push -u origin main
```

Para publicar el ZIP de Windows, crea una release en GitHub y adjunta `release/ReelEvaluator-Windows.zip`.

## Notas

- No subas videos, builds ni herramientas locales al repo. `.gitignore` ya excluye esos archivos.
- Si Whisper descarga modelos, se guardan fuera del codigo versionado.
- El resultado es una estimacion: no usa metricas reales de Instagram ni acceso al algoritmo interno.
