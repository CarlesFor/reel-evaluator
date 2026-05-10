from __future__ import annotations

from .models import AnalysisResult


def render_report(result: AnalysisResult) -> str:
    m = result.metrics
    rec = result.recommendation
    lines = [
        "REEL VIRALITY EVALUATOR",
        "",
        f"Video: {result.video_path}",
        f"Score de viralidad: {result.virality_score}/100",
        f"Probabilidad de recomendacion algoritmica: {rec.probability}%",
        f"Alcance esperado: {rec.expected_reach}",
        f"Decision simulada: {'RECOMENDARIA' if rec.should_recommend else 'NO RECOMENDARIA'}",
    ]
    if result.ai_analysis:
        lines.extend(
            [
                f"Analisis AI: {result.ai_analysis.model} | confianza {result.ai_analysis.confidence}/100",
                f"Resumen AI: {result.ai_analysis.summary}",
            ]
        )
    lines.extend(
        [
            "",
            "BREAKDOWN DE SCORING",
            f"- Hook: {m.hook}/20",
            f"- Retencion estimada: {m.estimated_retention}/20",
            f"- Claridad del contenido: {m.content_clarity}/15",
            f"- Estimulo visual: {m.visual_stimulation}/15",
            f"- Valor emocional: {m.emotional_value}/15",
            f"- Originalidad: {m.originality}/15",
            "",
            "POR QUE EL ALGORITMO LO RECOMENDARIA",
        ]
    )
    lines.extend(format_list(rec.reasons_for, fallback="No hay senales fuertes a favor."))
    lines.extend(["", "POR QUE EL ALGORITMO LO FRENARIA"])
    lines.extend(format_list(rec.reasons_against, fallback="No hay bloqueos graves detectados."))
    lines.extend(["", "ANALISIS BRUTALMENTE HONESTO"])
    lines.extend(format_list(result.brutal_analysis))
    lines.extend(["", "SENALES DETECTADAS"])
    lines.extend(
        [
            f"- Duracion: {result.metadata.duration_seconds}s | FPS: {result.metadata.fps} | Resolucion: {result.metadata.width}x{result.metadata.height}",
            f"- Palabras: {result.transcript.word_count} | Ritmo: {result.transcript.words_per_minute} ppm",
            f"- Hook aproximado: {result.transcript.hook_text or '(sin texto detectado)'}",
            f"- Frames muestreados: {result.visual.sampled_frames}",
            f"- Cambios de escena: {result.visual.scene_change_rate}",
            f"- Movimiento: {result.visual.motion_score}",
            f"- Caras: {result.visual.face_presence_rate}",
            f"- Texto en pantalla estimado: {result.visual.text_presence_rate}",
        ]
    )
    if result.visual.ocr_text:
        lines.extend(["", "OCR"])
        lines.extend(format_list(result.visual.ocr_text[:5]))
    if result.ai_analysis and result.ai_analysis.caveats:
        lines.extend(["", "LIMITACIONES DEL ANALISIS AI"])
        lines.extend(format_list(result.ai_analysis.caveats))
    lines.extend(["", "MEJORAS ACCIONABLES"])
    lines.extend(format_list(result.improvements, fallback="El video ya tiene senales razonables; testea variaciones de hook y duracion."))
    if result.warnings:
        lines.extend(["", "AVISOS"])
        lines.extend(format_list(result.warnings))
    return "\n".join(lines)


def format_list(items: list[str], fallback: str | None = None) -> list[str]:
    if not items and fallback:
        return [f"- {fallback}"]
    return [f"- {item}" for item in items]
