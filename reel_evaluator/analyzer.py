from __future__ import annotations

import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np

from .models import (
    AnalysisResult,
    MetricBreakdown,
    RecommendationSimulation,
    TranscriptAnalysis,
    VideoMetadata,
    VisualAnalysis,
)

EMOTIONAL_WORDS = {
    "miedo", "rabia", "odio", "amor", "dolor", "feliz", "triste", "ansiedad",
    "vergüenza", "verguenza", "impactante", "brutal", "increible", "increíble",
    "horrible", "precioso", "urgente", "fracaso", "exito", "éxito", "riesgo",
    "dinero", "gratis", "secreto", "problema", "solucion", "solución",
}

CURIOSITY_WORDS = {
    "por qué", "porque", "secreto", "nadie", "nunca", "siempre", "truco",
    "error", "mito", "verdad", "descubre", "mira", "atención", "atencion",
    "esto", "asi", "así", "antes", "despues", "después",
}

STORY_MARKERS = {
    "pero", "entonces", "hasta que", "cuando", "despues", "después",
    "al final", "por eso", "resultado", "aprendi", "aprendí",
}

FILLER_WORDS = {"eh", "mmm", "um", "bueno", "vale", "o sea", "osea", "literalmente"}


def analyze_video(
    video_path: str | Path,
    caption: str = "",
    frame_interval: float = 1.0,
    whisper_model: str = "base",
    transcript_override: str | None = None,
    use_ai: bool = True,
    ai_model: str = "gpt-5.4",
) -> AnalysisResult:
    path = Path(video_path)
    if not path.exists():
        raise FileNotFoundError(f"No existe el video: {path}")
    if path.suffix.lower() != ".mp4":
        raise ValueError("El input debe ser un archivo .mp4")

    metadata = read_metadata(path)
    transcript = (
        transcript_override.strip()
        if transcript_override is not None
        else transcribe_video(path, whisper_model)
    )
    transcript_analysis = analyze_transcript(transcript, caption, metadata.duration_seconds)
    visual_analysis = analyze_visuals(path, frame_interval)
    metrics = score_metrics(metadata, transcript_analysis, visual_analysis, caption)
    virality_score = round(
        metrics.hook
        + metrics.estimated_retention
        + metrics.content_clarity
        + metrics.visual_stimulation
        + metrics.emotional_value
        + metrics.originality,
        1,
    )
    recommendation = simulate_recommendation(virality_score, metrics, metadata)
    brutal_analysis = build_brutal_analysis(
        virality_score, metrics, transcript_analysis, visual_analysis, recommendation
    )
    improvements = build_improvements(metrics, transcript_analysis, visual_analysis, metadata)
    warnings = transcript_analysis.warnings + visual_analysis.warnings

    result = AnalysisResult(
        video_path=str(path),
        caption=caption,
        metadata=metadata,
        transcript=transcript_analysis,
        visual=visual_analysis,
        metrics=metrics,
        virality_score=virality_score,
        recommendation=recommendation,
        brutal_analysis=brutal_analysis,
        improvements=improvements,
        warnings=warnings,
    )
    if use_ai:
        from .ai_analysis import apply_ai_review

        result = apply_ai_review(result, ai_model)
    return result


def read_metadata(path: Path) -> VideoMetadata:
    capture = cv2.VideoCapture(str(path))
    if not capture.isOpened():
        raise ValueError(f"No se pudo abrir el video: {path}")
    fps = float(capture.get(cv2.CAP_PROP_FPS) or 0)
    frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    duration = frame_count / fps if fps > 0 else 0.0
    capture.release()
    return VideoMetadata(
        duration_seconds=round(duration, 2),
        fps=round(fps, 2),
        width=width,
        height=height,
        frame_count=frame_count,
    )


def transcribe_video(path: Path, whisper_model: str) -> str:
    try:
        import whisper
    except ImportError as exc:
        raise RuntimeError(
            "Whisper no esta instalado. Instala requirements.txt o usa --transcript."
        ) from exc

    ffmpeg_path = find_ffmpeg_executable()
    if not ffmpeg_path:
        raise RuntimeError("ffmpeg no esta disponible en PATH; Whisper lo necesita.")

    with tempfile.TemporaryDirectory() as tmp_dir:
        audio_path = Path(tmp_dir) / "audio.wav"
        subprocess.run(
            [
                ffmpeg_path,
                "-y",
                "-i",
                str(path),
                "-vn",
                "-acodec",
                "pcm_s16le",
                "-ar",
                "16000",
                "-ac",
                "1",
                str(audio_path),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        model = whisper.load_model(whisper_model, download_root=str(find_whisper_cache_dir()))
        result = model.transcribe(str(audio_path), fp16=False)
        return str(result.get("text", "")).strip()


def analyze_transcript(transcript: str, caption: str, duration_seconds: float) -> TranscriptAnalysis:
    warnings: list[str] = []
    normalized = normalize_text(" ".join([transcript, caption]).strip())
    transcript_norm = normalize_text(transcript)
    words = tokenize(transcript_norm)
    word_count = len(words)
    minutes = max(duration_seconds / 60, 0.1)
    wpm = word_count / minutes

    hook_text = first_words_for_seconds(transcript, duration_seconds, seconds=3)
    hook_norm = normalize_text(hook_text)
    hook_score = score_hook(hook_norm, transcript_norm, word_count, duration_seconds)

    emotional_count = count_terms(normalized, EMOTIONAL_WORDS)
    curiosity_count = count_terms(normalized, CURIOSITY_WORDS)
    clarity = score_clarity(transcript_norm, word_count, wpm)
    storytelling = score_storytelling(transcript_norm, word_count)

    if not transcript.strip():
        warnings.append("No se obtuvo transcripcion; el scoring de audio/texto pierde precision.")
    if word_count < 8 and duration_seconds > 5:
        warnings.append("La transcripcion es muy corta para estimar ritmo, claridad y storytelling.")

    return TranscriptAnalysis(
        transcript=transcript,
        hook_text=hook_text,
        word_count=word_count,
        words_per_minute=round(wpm, 1),
        emotional_word_count=emotional_count,
        curiosity_word_count=curiosity_count,
        clarity_score=round(clarity, 2),
        hook_score=round(hook_score, 2),
        storytelling_score=round(storytelling, 2),
        warnings=warnings,
    )


def analyze_visuals(path: Path, frame_interval: float) -> VisualAnalysis:
    warnings: list[str] = []
    capture = cv2.VideoCapture(str(path))
    fps = float(capture.get(cv2.CAP_PROP_FPS) or 0)
    if fps <= 0:
        capture.release()
        return VisualAnalysis(0, 0, 0, 0, 0, 0, 0, warnings=["No se pudo leer FPS del video."])

    face_detector = cv2.CascadeClassifier(
        os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml")
    )
    smile_detector = cv2.CascadeClassifier(
        os.path.join(cv2.data.haarcascades, "haarcascade_smile.xml")
    )

    step = max(1, int(fps * max(frame_interval, 0.2)))
    previous_gray: np.ndarray | None = None
    sampled = 0
    scene_changes = 0
    motion_values: list[float] = []
    face_frames = 0
    smile_frames = 0
    text_frames = 0
    ocr_text: list[str] = []
    ocr_attempts = 0
    tesseract_path = find_tesseract_executable()
    can_ocr = tesseract_path is not None
    pytesseract = None
    if can_ocr:
        try:
            import pytesseract as pytesseract_module

            pytesseract = pytesseract_module
            if tesseract_path != "tesseract":
                pytesseract.pytesseract.tesseract_cmd = tesseract_path
            configure_tessdata_prefix()
            ocr_lang = choose_tesseract_language(pytesseract)
        except ImportError:
            can_ocr = False
            ocr_lang = "eng"
    else:
        ocr_lang = "eng"
    if not can_ocr:
        warnings.append("OCR omitido: instala Tesseract y pytesseract para leer texto en pantalla.")

    frame_index = 0
    while True:
        ok, frame = capture.read()
        if not ok:
            break
        if frame_index % step != 0:
            frame_index += 1
            continue

        sampled += 1
        resized = resize_for_analysis(frame)
        gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)
        if previous_gray is not None:
            diff = cv2.absdiff(gray, previous_gray)
            motion = float(np.mean(diff)) / 255.0
            motion_values.append(motion)
            if motion > 0.16:
                scene_changes += 1
        previous_gray = gray

        faces = face_detector.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(32, 32))
        if len(faces) > 0:
            face_frames += 1
            if has_smile(gray, faces, smile_detector):
                smile_frames += 1

        text_like = estimate_text_presence(gray)
        if text_like:
            text_frames += 1

        if can_ocr and pytesseract is not None and text_like and ocr_attempts < 10:
            ocr_attempts += 1
            text = extract_ocr_text(pytesseract, resized, ocr_lang)
            if text and text not in ocr_text:
                ocr_text.append(text[:180])

        frame_index += 1

    capture.release()
    if sampled == 0:
        warnings.append("No se extrajeron frames para analisis visual.")

    denominator = max(sampled, 1)
    scene_rate = scene_changes / max(sampled - 1, 1)
    motion_score = clamp((float(np.mean(motion_values)) if motion_values else 0) / 0.12, 0, 1)
    face_rate = face_frames / denominator
    smile_rate = smile_frames / denominator
    text_rate = text_frames / denominator
    stimulation = clamp(
        (scene_rate * 0.35) + (motion_score * 0.35) + (text_rate * 0.15) + (face_rate * 0.15),
        0,
        1,
    )

    return VisualAnalysis(
        sampled_frames=sampled,
        scene_change_rate=round(scene_rate, 2),
        motion_score=round(motion_score, 2),
        face_presence_rate=round(face_rate, 2),
        smile_presence_rate=round(smile_rate, 2),
        text_presence_rate=round(text_rate, 2),
        stimulation_score=round(stimulation, 2),
        ocr_text=ocr_text,
        warnings=warnings,
    )


def score_metrics(
    metadata: VideoMetadata,
    transcript: TranscriptAnalysis,
    visual: VisualAnalysis,
    caption: str,
) -> MetricBreakdown:
    duration_factor = score_duration(metadata.duration_seconds)
    emotional_density = clamp((transcript.emotional_word_count + transcript.curiosity_word_count) / 6, 0, 1)
    retention_signal = (
        transcript.hook_score * 0.3
        + visual.stimulation_score * 0.35
        + duration_factor * 0.2
        + transcript.storytelling_score * 0.15
    )
    originality_signal = score_originality(transcript.transcript, caption, visual)
    emotional_signal = clamp(
        emotional_density * 0.55 + transcript.storytelling_score * 0.25 + visual.smile_presence_rate * 0.2,
        0,
        1,
    )

    return MetricBreakdown(
        hook=round(transcript.hook_score * 20, 1),
        estimated_retention=round(clamp(retention_signal, 0, 1) * 20, 1),
        content_clarity=round(transcript.clarity_score * 15, 1),
        visual_stimulation=round(visual.stimulation_score * 15, 1),
        emotional_value=round(emotional_signal * 15, 1),
        originality=round(originality_signal * 15, 1),
    )


def simulate_recommendation(
    virality_score: float, metrics: MetricBreakdown, metadata: VideoMetadata
) -> RecommendationSimulation:
    retention_ratio = metrics.estimated_retention / 20
    hook_ratio = metrics.hook / 20
    visual_ratio = metrics.visual_stimulation / 15
    clarity_ratio = metrics.content_clarity / 15
    probability = clamp(
        0.08
        + (virality_score / 100) * 0.5
        + retention_ratio * 0.18
        + hook_ratio * 0.12
        + visual_ratio * 0.08
        + clarity_ratio * 0.04,
        0.02,
        0.95,
    )
    if virality_score >= 82:
        reach = "Potencial viral"
    elif virality_score >= 65:
        reach = "Alto"
    elif virality_score >= 45:
        reach = "Medio"
    else:
        reach = "Bajo"

    reasons_for: list[str] = []
    reasons_against: list[str] = []
    add_reason(metrics.hook, 13, reasons_for, reasons_against, "hook inicial")
    add_reason(metrics.estimated_retention, 13, reasons_for, reasons_against, "retencion estimada")
    add_reason(metrics.visual_stimulation, 9, reasons_for, reasons_against, "dinamismo visual")
    add_reason(metrics.content_clarity, 10, reasons_for, reasons_against, "claridad del mensaje")
    if metadata.duration_seconds > 45:
        reasons_against.append("duracion larga para un primer test de recomendacion")
    elif 7 <= metadata.duration_seconds <= 30:
        reasons_for.append("duracion compatible con consumo rapido")

    return RecommendationSimulation(
        probability=round(probability * 100, 1),
        expected_reach=reach,
        should_recommend=probability >= 0.55,
        reasons_for=reasons_for,
        reasons_against=reasons_against,
    )


def build_brutal_analysis(
    virality_score: float,
    metrics: MetricBreakdown,
    transcript: TranscriptAnalysis,
    visual: VisualAnalysis,
    recommendation: RecommendationSimulation,
) -> list[str]:
    lines: list[str] = []
    if metrics.hook < 10:
        lines.append(
            "Este video NO engancha en los primeros 3 segundos: el inicio no promete un beneficio, conflicto o curiosidad clara."
        )
    else:
        lines.append("El hook inicial tiene algo de fuerza: al menos hay una razon para seguir mirando.")
    if metrics.estimated_retention < 10:
        lines.append(
            "La probabilidad de scroll es alta porque la retencion estimada sale floja: falta ritmo, giro o recompensa rapida."
        )
    if metrics.content_clarity < 8:
        lines.append("El mensaje se siente confuso o demasiado pobre en contexto; el algoritmo castiga cuando la gente no entiende rapido.")
    if metrics.visual_stimulation < 7:
        lines.append("Visualmente se queda plano: pocos cambios, poca energia o pocos elementos que reinicien la atencion.")
    if metrics.emotional_value < 7:
        lines.append("Esto no se volveria viral por emocion: no activa suficiente miedo, deseo, sorpresa, identificacion o tension.")
    if metrics.originality < 7:
        lines.append("La idea parece generica; no hay un angulo suficientemente distinto para justificar compartirlo.")
    if recommendation.should_recommend:
        lines.append(
            "El algoritmo tendria motivos para testearlo con mas gente, sobre todo si los primeros espectadores completan el video."
        )
    else:
        lines.append(
            "El algoritmo probablemente lo frenaria pronto: las senales combinadas no justifican ampliar distribucion."
        )
    if transcript.words_per_minute > 190:
        lines.append("El ritmo verbal es alto; puede sentirse intenso, pero tambien puede perder claridad.")
    elif 0 < transcript.words_per_minute < 105:
        lines.append("El ritmo verbal es lento para formato corto; deja demasiados huecos para que el usuario haga scroll.")
    if visual.face_presence_rate < 0.2:
        lines.append("Hay poca presencia humana detectable; eso reduce conexion y lectura emocional.")
    return lines or [f"Score {virality_score}/100: correcto, pero sin una senal dominante clara."]


def build_improvements(
    metrics: MetricBreakdown,
    transcript: TranscriptAnalysis,
    visual: VisualAnalysis,
    metadata: VideoMetadata,
) -> list[str]:
    improvements: list[str] = []
    if metrics.hook < 14:
        improvements.append("Regraba los primeros 3 segundos con una frase tipo: 'Estas haciendo X mal por esta razon' o 'Nadie te cuenta esto sobre X'.")
    if metrics.estimated_retention < 14:
        improvements.append("Mete un cambio visual o avance de idea cada 1-2 segundos: corte, zoom, texto, prueba, ejemplo o giro.")
    if metrics.content_clarity < 11:
        improvements.append("Reduce el mensaje a una sola promesa: problema, tension, solucion y resultado en ese orden.")
    if metrics.visual_stimulation < 10:
        improvements.append("Anade subtitulos grandes, cortes mas marcados y planos B-roll que ilustren cada punto.")
    if metrics.emotional_value < 10:
        improvements.append("Sube la carga emocional: coste de no actuar, beneficio concreto, contradiccion o historia personal.")
    if metrics.originality < 10:
        improvements.append("Busca un angulo menos obvio: opinion contraria, dato raro, experimento propio o comparacion inesperada.")
    if metadata.duration_seconds > 35:
        improvements.append("Prueba una version de 15-25 segundos; elimina contexto que no cambie la decision de seguir mirando.")
    if transcript.word_count == 0:
        improvements.append("Incluye voz, subtitulos o texto en pantalla; sin semantica clara el analisis y el algoritmo tienen menos senales.")
    if visual.face_presence_rate < 0.2:
        improvements.append("Si encaja con el contenido, muestra cara o reaccion humana en los momentos de mayor tension.")
    return improvements[:8]


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def tokenize(text: str) -> list[str]:
    return re.findall(r"[\wáéíóúüñ]+", text.lower(), flags=re.IGNORECASE)


def first_words_for_seconds(transcript: str, duration_seconds: float, seconds: float) -> str:
    words = transcript.split()
    if not words:
        return ""
    estimated_words = max(8, math.ceil(len(words) * min(seconds / max(duration_seconds, seconds), 1)))
    return " ".join(words[:estimated_words])


def count_terms(text: str, terms: set[str]) -> int:
    count = 0
    for term in terms:
        if " " in term:
            count += text.count(term)
        else:
            count += len(re.findall(rf"\b{re.escape(term)}\b", text))
    return count


def score_hook(hook: str, transcript: str, word_count: int, duration_seconds: float) -> float:
    if not hook:
        return 0.15
    score = 0.2
    if "?" in hook or any(term in hook for term in CURIOSITY_WORDS):
        score += 0.3
    if count_terms(hook, EMOTIONAL_WORDS) > 0:
        score += 0.2
    if re.search(r"\b(no|nunca|nadie|error|secreto|verdad|problema|gratis)\b", hook):
        score += 0.15
    if word_count > 0 and duration_seconds > 0 and (word_count / max(duration_seconds, 1)) >= 2.0:
        score += 0.1
    if len(tokenize(hook)) > 22:
        score -= 0.1
    if transcript.startswith(("hola", "buenas", "hey", "soy ")):
        score -= 0.15
    return clamp(score, 0, 1)


def score_clarity(text: str, word_count: int, wpm: float) -> float:
    if word_count == 0:
        return 0.2
    score = 0.55
    sentence_count = max(1, len(re.findall(r"[.!?]", text)))
    avg_sentence_words = word_count / sentence_count
    filler_count = count_terms(text, FILLER_WORDS)
    if 105 <= wpm <= 175:
        score += 0.2
    elif 80 <= wpm <= 210:
        score += 0.1
    else:
        score -= 0.1
    if avg_sentence_words <= 18:
        score += 0.15
    elif avg_sentence_words > 30:
        score -= 0.15
    if filler_count <= 1:
        score += 0.1
    else:
        score -= min(0.2, filler_count * 0.04)
    return clamp(score, 0, 1)


def score_storytelling(text: str, word_count: int) -> float:
    if word_count < 8:
        return 0.2
    marker_count = count_terms(text, STORY_MARKERS)
    score = 0.25 + min(marker_count * 0.12, 0.45)
    if re.search(r"\b(yo|me|mi|nos|aprendi|aprendí|pase|pasé)\b", text):
        score += 0.15
    if re.search(r"\b(problema|reto|error|fracaso|resultado|solucion|solución)\b", text):
        score += 0.15
    return clamp(score, 0, 1)


def score_duration(duration: float) -> float:
    if 7 <= duration <= 25:
        return 1.0
    if 25 < duration <= 40:
        return 0.75
    if 3 <= duration < 7:
        return 0.65
    if 40 < duration <= 60:
        return 0.45
    return 0.3


def score_originality(transcript: str, caption: str, visual: VisualAnalysis) -> float:
    text = normalize_text(f"{transcript} {caption}")
    words = tokenize(text)
    unique_ratio = len(set(words)) / max(len(words), 1)
    signal = 0.35 + clamp((unique_ratio - 0.35) / 0.45, 0, 1) * 0.25
    if count_terms(text, {"experimento", "caso", "dato", "probé", "probe", "analice", "analicé"}) > 0:
        signal += 0.2
    if visual.ocr_text:
        signal += 0.08
    if len(words) < 12:
        signal -= 0.15
    return clamp(signal, 0, 1)


def resize_for_analysis(frame: np.ndarray) -> np.ndarray:
    height, width = frame.shape[:2]
    target_width = 640
    if width <= target_width:
        return frame
    ratio = target_width / width
    return cv2.resize(frame, (target_width, int(height * ratio)))


def has_smile(gray: np.ndarray, faces: np.ndarray, smile_detector: cv2.CascadeClassifier) -> bool:
    for (x, y, w, h) in faces:
        roi = gray[y : y + h, x : x + w]
        smiles = smile_detector.detectMultiScale(roi, scaleFactor=1.7, minNeighbors=20)
        if len(smiles) > 0:
            return True
    return False


def estimate_text_presence(gray: np.ndarray) -> bool:
    edges = cv2.Canny(gray, 80, 160)
    horizontal_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (12, 2))
    connected = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, horizontal_kernel)
    contours, _ = cv2.findContours(connected, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    candidates = 0
    height, width = gray.shape[:2]
    for contour in contours:
        x, y, w, h = cv2.boundingRect(contour)
        area_ratio = (w * h) / (width * height)
        if 0.001 <= area_ratio <= 0.08 and w > h * 2 and 8 <= h <= height * 0.18:
            candidates += 1
    return candidates >= 2


def choose_tesseract_language(pytesseract_module) -> str:
    try:
        languages = set(pytesseract_module.get_languages(config=""))
    except Exception:
        return "eng"
    if "spa" in languages and "eng" in languages:
        return "spa+eng"
    if "spa" in languages:
        return "spa"
    return "eng"


def configure_tessdata_prefix() -> None:
    candidates = [
        resource_base_dir() / ".tools" / "tessdata",
        resource_base_dir() / ".tools" / "Tesseract-OCR" / "tessdata",
    ]
    for local_tessdata in candidates:
        if local_tessdata.exists():
            os.environ["TESSDATA_PREFIX"] = str(local_tessdata)
            return


def extract_ocr_text(pytesseract_module, frame: np.ndarray, lang: str) -> str:
    crops = build_ocr_crops(frame)
    results: list[tuple[str, float]] = []
    for crop in crops:
        for prepared in prepare_ocr_images(crop):
            candidate = extract_ocr_candidate(
                pytesseract_module,
                prepared,
                lang,
                6,
            )
            if candidate is not None:
                results.append(candidate)
    return best_ocr_result(results)


def build_ocr_crops(frame: np.ndarray) -> list[np.ndarray]:
    height, width = frame.shape[:2]
    return [
        frame,
        frame[: int(height * 0.34), :],
        frame[int(height * 0.62) :, :],
    ]


def prepare_ocr_images(image: np.ndarray) -> list[np.ndarray]:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    scale = 2.0 if max(gray.shape[:2]) < 1200 else 1.4
    enlarged = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    denoised = cv2.bilateralFilter(enlarged, 7, 45, 45)
    adaptive = cv2.adaptiveThreshold(
        denoised,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        31,
        9,
    )
    _, otsu = cv2.threshold(denoised, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return [denoised, adaptive]


def clean_ocr_text(text: str) -> str:
    cleaned = re.sub(r"\s+", " ", text).strip()
    cleaned = re.sub(r"[|_~`^{}\[\]<>]+", "", cleaned).strip()
    if len(cleaned) < 3:
        return ""
    alnum_count = len(re.findall(r"[A-Za-z0-9ÁÉÍÓÚÜÑáéíóúüñ]", cleaned))
    if alnum_count < 3:
        return ""
    return cleaned


def extract_ocr_candidate(
    pytesseract_module,
    image: np.ndarray,
    lang: str,
    page_segmentation_mode: int,
) -> tuple[str, float] | None:
    try:
        data = pytesseract_module.image_to_data(
            image,
            lang=lang,
            config=f"--psm {page_segmentation_mode}",
            output_type=pytesseract_module.Output.DICT,
        )
    except Exception:
        return None

    words: list[str] = []
    confidences: list[float] = []
    for raw_word, raw_confidence in zip(data.get("text", []), data.get("conf", [])):
        word = clean_ocr_word(str(raw_word))
        if not word:
            continue
        try:
            confidence = float(raw_confidence)
        except ValueError:
            continue
        if confidence < 48:
            continue
        words.append(word)
        confidences.append(confidence)

    if not words:
        return None

    text = clean_ocr_text(" ".join(words))
    if not is_useful_ocr_text(text, confidences):
        return None

    avg_confidence = sum(confidences) / len(confidences)
    score = avg_confidence + min(len(words), 12) * 2
    return text, score


def clean_ocr_word(word: str) -> str:
    cleaned = re.sub(r"^[^\wÁÉÍÓÚÜÑáéíóúüñ]+|[^\wÁÉÍÓÚÜÑáéíóúüñ:.,%+-]+$", "", word.strip())
    cleaned = re.sub(r"[^\wÁÉÍÓÚÜÑáéíóúüñ:.,%+-]", "", cleaned)
    if len(cleaned) <= 1 and not cleaned.isdigit():
        return ""
    if not re.search(r"[A-Za-z0-9ÁÉÍÓÚÜÑáéíóúüñ]", cleaned):
        return ""
    return cleaned


def is_useful_ocr_text(text: str, confidences: list[float]) -> bool:
    words = re.findall(r"[A-Za-z0-9ÁÉÍÓÚÜÑáéíóúüñ][\wÁÉÍÓÚÜÑáéíóúüñ:.,%+-]*", text)
    if len(words) < 3:
        return False
    letter_words = [word for word in words if re.search(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]{2,}", word)]
    if len(letter_words) < 2:
        return False
    avg_confidence = sum(confidences) / max(len(confidences), 1)
    if avg_confidence < 58 and len(words) < 6:
        return False
    punctuation_noise = len(re.findall(r"[.,:;%+-]", text))
    if punctuation_noise > len(words) * 1.8:
        return False
    return True


def best_ocr_result(results: list[tuple[str, float]]) -> str:
    if not results:
        return ""
    best_by_text: dict[str, float] = {}
    for text, score in results:
        best_by_text[text] = max(score, best_by_text.get(text, 0))
    return max(best_by_text.items(), key=lambda item: (item[1], len(item[0])))[0]


def find_tesseract_executable() -> str | None:
    path = shutil.which("tesseract")
    if path:
        return path
    candidates = []
    env_path = os.environ.get("TESSERACT_CMD")
    if env_path:
        candidates.append(Path(env_path))
    candidates.extend([
        resource_base_dir() / ".tools" / "Tesseract-OCR" / "tesseract.exe",
        Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
        Path(r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"),
        Path.home() / "AppData" / "Local" / "Programs" / "Tesseract-OCR" / "tesseract.exe",
    ])
    for candidate in candidates:
        if candidate.exists():
            return str(candidate)
    return None


def find_ffmpeg_executable() -> str | None:
    path = shutil.which("ffmpeg")
    if path:
        return path
    bundled = resource_base_dir() / ".tools" / "ffmpeg" / "ffmpeg.exe"
    if bundled.exists():
        return str(bundled)
    return None


def find_whisper_cache_dir() -> Path:
    bundled = resource_base_dir() / ".tools" / "whisper"
    if bundled.exists():
        return bundled
    return Path.home() / ".cache" / "whisper"


def resource_base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parent.parent


def add_reason(value: float, threshold: float, good: list[str], bad: list[str], label: str) -> None:
    if value >= threshold:
        good.append(f"{label} por encima del minimo competitivo")
    else:
        bad.append(f"{label} insuficiente para ampliar distribucion")


def clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(maximum, value))
