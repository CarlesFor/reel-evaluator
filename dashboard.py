from __future__ import annotations

import json
import os
import tempfile
from html import escape
from pathlib import Path

import streamlit as st

from reel_evaluator.ai_analysis import analyze_script_review
from reel_evaluator.analyzer import analyze_video


st.set_page_config(
    page_title="Reel Virality Evaluator",
    page_icon="",
    layout="wide",
    initial_sidebar_state="expanded",
)


CSS = """
<style>
  .block-container {
    padding-top: 1.25rem;
    padding-bottom: 2rem;
    max-width: 1280px;
  }
  [data-testid="stMetricValue"] {
    font-size: 2rem;
  }
  .status-pill {
    display: inline-block;
    padding: 0.25rem 0.55rem;
    border-radius: 6px;
    background: #eef2ff;
    color: #26316f;
    font-size: 0.85rem;
    font-weight: 700;
  }
  .muted {
    color: #5f6773;
    font-size: 0.95rem;
  }
  .section-title {
    font-size: 1rem;
    font-weight: 800;
    margin: 0.4rem 0 0.6rem;
  }
  .signal-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 1rem;
    margin-top: 0.4rem;
  }
  .signal-column {
    border-radius: 8px;
    border: 1px solid #d7dee8;
    overflow: hidden;
    background: #ffffff;
    color: #111827;
  }
  .signal-header {
    padding: 0.75rem 0.9rem;
    font-size: 0.95rem;
    font-weight: 800;
    border-bottom: 1px solid #d7dee8;
  }
  .signal-header.good {
    background: #eaf7ef;
    color: #17633a;
  }
  .signal-header.bad {
    background: #fdecec;
    color: #9f1d1d;
  }
  .signal-list {
    margin: 0;
    padding: 0.7rem 0.9rem 0.8rem 1.55rem;
    color: #111827;
  }
  .signal-list li {
    margin: 0.35rem 0;
    line-height: 1.38;
    color: #111827;
  }
  .signal-list li::marker {
    color: #475569;
    font-weight: 700;
  }
  .insight-panel {
    border: 1px solid #d7dee8;
    border-radius: 8px;
    background: #ffffff;
    padding: 0.75rem 0.9rem;
    min-height: 100%;
    color: #111827;
  }
  .insight-panel.brutal {
    border-left: 5px solid #d97706;
    background: #fffbeb;
  }
  .insight-panel.action {
    border-left: 5px solid #2563eb;
    background: #eff6ff;
  }
  .insight-panel h4 {
    margin: 0 0 0.55rem;
    font-size: 0.98rem;
    color: #111827;
  }
  .insight-list {
    margin: 0;
    padding-left: 1.2rem;
    color: #111827;
  }
  .insight-list li {
    margin: 0.45rem 0;
    line-height: 1.42;
    color: #111827;
  }
  .insight-list li::marker {
    color: #475569;
    font-weight: 700;
  }
  @media (max-width: 900px) {
    .signal-grid {
      grid-template-columns: 1fr;
    }
  }
</style>
"""


def main() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
    st.title("Reel Virality Evaluator")
    st.caption("Dashboard local para analizar videos cortos y guiones con GPT.")

    with st.sidebar:
        st.header("Input")
        mode = st.radio("Modalidad", ["Analizar video", "Revisar guion"], horizontal=False)
        caption = st.text_area("Caption del post", height=100)

        uploaded_video = None
        transcript_text = ""
        transcript_file = None
        script_text = ""
        script_file = None
        if mode == "Analizar video":
            uploaded_video = st.file_uploader("Video .mp4", type=["mp4"])
            transcript_text = st.text_area(
                "Transcript manual opcional",
                height=140,
                placeholder="Pegalo aqui si quieres evitar Whisper o corregir la transcripcion.",
            )
            transcript_file = st.file_uploader("O subir transcript .txt", type=["txt"])
        else:
            script_text = st.text_area(
                "Guion del Reel",
                height=260,
                placeholder="Pega aqui el guion antes de grabarlo.",
            )
            script_file = st.file_uploader("O subir guion .txt", type=["txt"])

        st.divider()
        if mode == "Analizar video":
            frame_interval = st.slider("Intervalo visual entre frames", 0.5, 3.0, 1.0, 0.5)
            whisper_model = st.selectbox("Modelo Whisper", ["tiny", "base", "small", "medium"], index=1)
        else:
            frame_interval = 1.0
            whisper_model = "base"

        st.divider()
        use_ai = True
        st.markdown("**Analisis GPT obligatorio**")
        ai_model = st.text_input("Modelo OpenAI", value="gpt-5.4")
        api_key = st.text_input(
            "OPENAI_API_KEY",
            type="password",
            placeholder="Opcional si ya esta en el entorno",
        )
        button_label = "Analizar video" if mode == "Analizar video" else "Revisar guion"
        analyze_clicked = st.button(button_label, type="primary", use_container_width=True)

    if mode == "Revisar guion":
        render_script_mode(script_text, script_file, caption, api_key, ai_model, analyze_clicked)
        return

    if uploaded_video is None:
        render_empty_state()
        return

    if not analyze_clicked:
        left, right = st.columns([0.38, 0.62], gap="large")
        with left:
            st.markdown('<div class="section-title">Preview</div>', unsafe_allow_html=True)
            st.video(uploaded_video)
            st.markdown('<p class="muted">Se extraen transcript y senales del video para que GPT haga la evaluacion final.</p>', unsafe_allow_html=True)
        with right:
            st.info("Configura caption, transcript/API key si hace falta y pulsa Analizar video.")
        return

    transcript_override = read_transcript_override(transcript_text, transcript_file)
    if use_ai and api_key:
        os.environ["OPENAI_API_KEY"] = api_key

    with st.spinner("Analizando video..."):
        try:
            video_path = persist_upload(uploaded_video)
            result = analyze_video(
                video_path=video_path,
                caption=caption,
                frame_interval=frame_interval,
                whisper_model=whisper_model,
                transcript_override=transcript_override,
                use_ai=use_ai,
                ai_model=ai_model,
            )
        except Exception as exc:
            st.error(str(exc))
            return

    with st.expander("Preview del video", expanded=False):
        st.video(uploaded_video)
        st.markdown('<p class="muted">Se extraen transcript y senales del video para que GPT haga la evaluacion final.</p>', unsafe_allow_html=True)

    render_results(result)


def render_empty_state() -> None:
    cols = st.columns([0.52, 0.48], gap="large")
    with cols[0]:
        st.subheader("Analiza un reel sin consola")
        st.write(
            "Sube un MP4, anade caption y ejecuta el analisis desde la barra lateral. "
            "Puedes usar Whisper local o pegar una transcripcion manual."
        )
    with cols[1]:
        st.markdown("**Que veras**")
        st.write("- Score de viralidad y probabilidad de recomendacion con GPT")
        st.write("- Breakdown de hook, retencion, claridad, estimulo, emocion y originalidad")
        st.write("- Motivos por los que el algoritmo lo impulsaria o frenaria")
        st.write("- Critica honesta y mejoras accionables")


def render_script_mode(script_text: str, script_file, caption: str, api_key: str, ai_model: str, analyze_clicked: bool) -> None:
    cols = st.columns([0.44, 0.56], gap="large")
    script = read_text_input(script_text, script_file)
    with cols[0]:
        st.subheader("Revisa el guion antes de grabar")
        st.write(
            "Pega el texto del Reel y el modelo lo evaluara como audiencia fria: hook, promesa, "
            "retencion, emocion, compartibilidad y cierre."
        )
        if script:
            st.text_area("Guion cargado", value=script, height=320, disabled=True)
        else:
            st.info("Pega un guion o sube un .txt desde la barra lateral.")

    if not analyze_clicked:
        with cols[1]:
            st.info("Cuando tengas el guion, pulsa Revisar guion para recibir mejoras y versiones alternativas.")
        return

    if api_key:
        os.environ["OPENAI_API_KEY"] = api_key

    with st.spinner("Revisando guion..."):
        try:
            review = analyze_script_review(script=script or "", caption=caption, model=ai_model)
        except Exception as exc:
            with cols[1]:
                st.error(str(exc))
            return

    with cols[1]:
        render_script_review(review)


def render_results(result) -> None:
    st.markdown('<div class="section-title">Resultado</div>', unsafe_allow_html=True)
    top = st.columns(4)
    top[0].metric("Score", f"{result.virality_score}/100")
    top[1].metric("Prob. recomendacion", f"{result.recommendation.probability}%")
    top[2].metric("Alcance", result.recommendation.expected_reach)
    top[3].metric("Decision", "Recomienda" if result.recommendation.should_recommend else "Frena")

    if result.ai_analysis:
        st.markdown(
            f'<span class="status-pill">AI: {result.ai_analysis.model} | confianza {result.ai_analysis.confidence}/100</span>',
            unsafe_allow_html=True,
        )
        st.write(result.ai_analysis.summary)

    st.divider()
    st.markdown('<div class="section-title">Breakdown</div>', unsafe_allow_html=True)
    metric_values = {
        "Hook": (result.metrics.hook, 20),
        "Retencion": (result.metrics.estimated_retention, 20),
        "Claridad": (result.metrics.content_clarity, 15),
        "Estimulo visual": (result.metrics.visual_stimulation, 15),
        "Valor emocional": (result.metrics.emotional_value, 15),
        "Originalidad": (result.metrics.originality, 15),
    }
    for label, (value, maximum) in metric_values.items():
        st.progress(value / maximum, text=f"{label}: {value}/{maximum}")

    st.markdown('<div class="section-title">Senales de recomendacion</div>', unsafe_allow_html=True)
    render_recommendation_table(
        result.recommendation.reasons_for,
        result.recommendation.reasons_against,
    )

    st.divider()
    analysis_cols = st.columns(2, gap="large")
    with analysis_cols[0]:
        render_insight_panel("Analisis brutalmente honesto", result.brutal_analysis, "brutal")
    with analysis_cols[1]:
        render_insight_panel("Mejoras accionables", result.improvements, "action")

    st.divider()
    signal_cols = st.columns(3)
    signal_cols[0].metric("Duracion", f"{result.metadata.duration_seconds}s")
    signal_cols[1].metric("Ritmo", f"{result.transcript.words_per_minute} ppm")
    signal_cols[2].metric("Frames", result.visual.sampled_frames)

    if result.ai_analysis and result.ai_analysis.caveats:
        with st.expander("Limitaciones del analisis AI"):
            render_bullets(result.ai_analysis.caveats)

    if result.warnings:
        with st.expander("Avisos"):
            render_bullets(result.warnings)

    with st.expander("JSON completo"):
        st.json(result.to_dict())
        st.download_button(
            "Descargar JSON",
            json.dumps(result.to_dict(), ensure_ascii=False, indent=2),
            file_name="reel_analysis.json",
            mime="application/json",
        )


def render_script_review(review) -> None:
    st.markdown('<div class="section-title">Resultado del guion</div>', unsafe_allow_html=True)
    top = st.columns(3)
    top[0].metric("Nota global", f"{review.global_score}/100")
    top[1].metric("Clasificacion", review.classification)
    top[2].metric("Confianza", f"{review.confidence}/100")
    st.markdown(
        f'<span class="status-pill">AI: {review.model}</span>',
        unsafe_allow_html=True,
    )
    st.write(review.diagnosis)

    st.divider()
    st.markdown('<div class="section-title">Puntuacion por categorias</div>', unsafe_allow_html=True)
    category_maximums = {
        "Hook inicial": ("hook_inicial", 10),
        "Claridad de la promesa": ("claridad_promesa", 10),
        "Especificidad del problema": ("especificidad_problema", 10),
        "Retencion": ("retencion", 15),
        "Originalidad y angulo": ("originalidad_angulo", 10),
        "Valor practico": ("valor_practico", 10),
        "Emocion": ("emocion", 10),
        "Compartibilidad": ("compartibilidad", 10),
        "Estructura narrativa": ("estructura_narrativa", 10),
        "Cierre y CTA": ("cierre_cta", 5),
    }
    for label, (key, maximum) in category_maximums.items():
        value = review.category_scores.get(key, 0)
        st.progress(min(value / maximum, 1), text=f"{label}: {value}/{maximum}")

    st.markdown('<div class="section-title">Metricas internas adaptadas</div>', unsafe_allow_html=True)
    adapted = {
        "Hook": (review.adapted_metrics.hook, 20),
        "Retencion estimada": (review.adapted_metrics.estimated_retention, 20),
        "Claridad": (review.adapted_metrics.content_clarity, 15),
        "Estimulo visual potencial": (review.adapted_metrics.visual_stimulation, 15),
        "Valor emocional": (review.adapted_metrics.emotional_value, 15),
        "Originalidad": (review.adapted_metrics.originality, 15),
    }
    for label, (value, maximum) in adapted.items():
        st.progress(min(value / maximum, 1), text=f"{label}: {value}/{maximum}")

    st.divider()
    cols = st.columns(2, gap="large")
    with cols[0]:
        st.markdown('<div class="section-title">Que funciona bien</div>', unsafe_allow_html=True)
        render_bullets(review.what_works, "No hay fortalezas claras.")
    with cols[1]:
        st.markdown('<div class="section-title">Que frena el potencial</div>', unsafe_allow_html=True)
        render_bullets(review.blockers, "No hay bloqueos graves detectados.")

    st.divider()
    st.markdown('<div class="section-title">Nivel actual</div>', unsafe_allow_html=True)
    st.write(review.current_level)

    st.markdown('<div class="section-title">Mejoras recomendadas</div>', unsafe_allow_html=True)
    for label, value in review.recommended_improvements.items():
        st.write(f"- **{label.replace('_', ' ').title()}**: {value}")

    with st.expander("Version mejorada del script", expanded=True):
        st.write(review.improved_script)
    with st.expander("Version alternativa mas viral"):
        st.write(review.viral_alternative)
    with st.expander("Hooks alternativos"):
        render_bullets(review.hook_alternatives)
    if review.caveats:
        with st.expander("Limitaciones"):
            render_bullets(review.caveats)
    with st.expander("JSON completo"):
        st.json(review.to_dict())
        st.download_button(
            "Descargar JSON",
            json.dumps(review.to_dict(), ensure_ascii=False, indent=2),
            file_name="script_review.json",
            mime="application/json",
        )


def render_recommendation_table(reasons_for: list[str], reasons_against: list[str]) -> None:
    good_items = reasons_for or ["No hay senales fuertes a favor."]
    bad_items = reasons_against or ["No hay bloqueos graves detectados."]
    html = f"""
    <div class="signal-grid">
      <div class="signal-column">
        <div class="signal-header good">Por que lo recomendaria</div>
        <ol class="signal-list">{render_html_items(good_items)}</ol>
      </div>
      <div class="signal-column">
        <div class="signal-header bad">Por que lo frenaria</div>
        <ol class="signal-list">{render_html_items(bad_items)}</ol>
      </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


def render_insight_panel(title: str, items: list[str], variant: str) -> None:
    panel_items = items or ["No hay suficientes senales para generar este bloque."]
    html = f"""
    <div class="insight-panel {escape(variant)}">
      <h4>{escape(title)}</h4>
      <ol class="insight-list">{render_html_items(panel_items)}</ol>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


def render_html_items(items: list[str]) -> str:
    return "".join(f"<li>{escape(str(item))}</li>" for item in items)


def render_bullets(items: list[str], fallback: str | None = None) -> None:
    if not items and fallback:
        st.write(f"- {fallback}")
        return
    for item in items:
        st.write(f"- {item}")


def read_transcript_override(transcript_text: str, transcript_file) -> str | None:
    if transcript_text.strip():
        return transcript_text.strip()
    if transcript_file is not None:
        return transcript_file.read().decode("utf-8").strip()
    return None


def read_text_input(text: str, uploaded_file) -> str | None:
    if text.strip():
        return text.strip()
    if uploaded_file is not None:
        return uploaded_file.read().decode("utf-8").strip()
    return None


def persist_upload(uploaded_video) -> Path:
    upload_dir = Path(tempfile.gettempdir()) / "reel_evaluator_uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    path = upload_dir / uploaded_video.name
    path.write_bytes(uploaded_video.getbuffer())
    return path


if __name__ == "__main__":
    main()
