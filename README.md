# Reel Evaluator

Herramienta para estimar el potencial de viralidad de reels y videos cortos `.mp4`. Incluye dashboard visual con Streamlit y CLI para automatizar analisis desde terminal.

## Descargar y usar en Windows

Si solo quieres usar la app, descarga el ZIP de la ultima release:

```text
ReelEvaluator-Windows.zip
```

No necesitas instalar Python, ffmpeg, Tesseract ni librerias Python.

Pasos:

1. Entra en la seccion **Releases** de este repo.
2. Descarga `ReelEvaluator-Windows.zip`.
3. Descomprime el ZIP.
4. Abre la carpeta `ReelEvaluator`.
5. Haz doble click en `ReelEvaluator.exe`.
6. Se abrira el navegador con la herramienta.

Si Windows muestra un aviso de seguridad, pulsa **Mas informacion** y despues **Ejecutar de todas formas**.

## Que hace

- Extrae metadatos del video: duracion, FPS, resolucion y frames.
- Transcribe audio con Whisper, salvo que pases una transcripcion manual.
- Analiza senales visuales: movimiento, cortes, caras, sonrisas, texto en pantalla y OCR opcional.
- Calcula score de viralidad `0-100`, probabilidad simulada de recomendacion y alcance esperado.
- Puede usar OpenAI para generar un diagnostico critico con recomendaciones concretas.

## API key

La app no incluye ninguna API key.

Para usar el analisis experto con IA, pega tu `OPENAI_API_KEY` en la barra lateral del dashboard o configuralo como variable de entorno.

## Instalacion desde codigo

Esta ruta es solo para desarrollo o para ejecutar el proyecto desde el codigo fuente.

Requisitos:

- Python 3.12 o superior.
- `ffmpeg` disponible en `PATH` para transcribir audio con Whisper.
- Opcional: Tesseract OCR para leer texto real en pantalla.
- Opcional: una API key de OpenAI para el analisis experto.

En Windows:

```powershell
.\install.ps1
```

Esto crea `.venv`, instala dependencias y registra los comandos locales.

Para abrir el dashboard:

```powershell
.\run_dashboard.ps1
```

Instalacion manual:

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

Para crear una release publica:

1. Ejecuta `.\build_windows.ps1`.
2. En GitHub, abre **Releases**.
3. Crea una nueva release, por ejemplo `v0.1.0`.
4. Adjunta `release/ReelEvaluator-Windows.zip`.
5. Publica la release.

## Tests

```powershell
python -m unittest
```

## Notas

- No subas videos, builds ni herramientas locales al repo. `.gitignore` ya excluye esos archivos.
- Si Whisper descarga modelos, se guardan fuera del codigo versionado.
- El resultado es una estimacion: no usa metricas reales de Instagram ni acceso al algoritmo interno.
