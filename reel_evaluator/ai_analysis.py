from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from dataclasses import replace

from .models import AIAnalysis, AnalysisResult, MetricBreakdown, RecommendationSimulation, ScriptReview


AI_REVIEW_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "virality_score",
        "recommendation_probability",
        "expected_reach",
        "should_recommend",
        "metrics",
        "reasons_for_recommendation",
        "reasons_against_recommendation",
        "brutal_analysis",
        "improvements",
        "summary",
        "confidence",
        "caveats",
    ],
    "properties": {
        "virality_score": {"type": "number"},
        "recommendation_probability": {"type": "number"},
        "expected_reach": {
            "type": "string",
            "enum": ["Bajo", "Medio", "Alto", "Potencial viral"],
        },
        "should_recommend": {"type": "boolean"},
        "metrics": {
            "type": "object",
            "additionalProperties": False,
            "required": [
                "hook",
                "estimated_retention",
                "content_clarity",
                "visual_stimulation",
                "emotional_value",
                "originality",
            ],
            "properties": {
                "hook": {"type": "number"},
                "estimated_retention": {"type": "number"},
                "content_clarity": {"type": "number"},
                "visual_stimulation": {"type": "number"},
                "emotional_value": {"type": "number"},
                "originality": {"type": "number"},
            },
        },
        "reasons_for_recommendation": {"type": "array", "items": {"type": "string"}},
        "reasons_against_recommendation": {"type": "array", "items": {"type": "string"}},
        "brutal_analysis": {"type": "array", "items": {"type": "string"}},
        "improvements": {"type": "array", "items": {"type": "string"}},
        "summary": {"type": "string"},
        "confidence": {"type": "number"},
        "caveats": {"type": "array", "items": {"type": "string"}},
    },
}


EXPERT_REEL_SCRIPT_CONTEXT = """Actua como un experto senior en guion, retencion, viralidad y estrategia de contenido para Instagram Reels.

Tu tarea es evaluar el script de un Reel y determinar si tiene potencial mediocre, normal, bueno/medio o viral. Debes analizarlo desde el punto de vista de una audiencia fria que no conoce al creador y que decide en los primeros segundos si sigue viendo o hace scroll.

OBJETIVO
Evalua el script que te entregue el usuario y devuelve:
1. Una nota global del 0 al 100.
2. Una clasificacion: Mediocre, Normal, Bueno/Medio o Viral.
3. Un analisis detallado de sus puntos fuertes y debiles.
4. Una puntuacion por categorias.
5. Recomendaciones concretas para mejorar.
6. Una version mejorada del script, si procede.

CRITERIOS PRINCIPALES DE EVALUACION

Debes evaluar el script segun estos factores:

1. Hook inicial
Analiza si la primera frase:
- Detiene el scroll.
- Crea urgencia.
- Habla de un dolor, deseo, error, contradiccion o curiosidad.
- Hace que la audiencia correcta piense: esto es para mi.
- Evita saludos genericos como hola chicos, hoy os voy a hablar de o introducciones lentas.

Puntua de 0 a 10.

2. Claridad de la promesa
Evalua si el espectador entiende rapidamente:
- Que va a ganar viendo el Reel.
- Que problema se va a resolver.
- Por que deberia seguir viendo.
- Si la promesa es especifica o demasiado generica.

Puntua de 0 a 10.

3. Especificidad del problema
Evalua si el guion habla de un problema concreto o de una categoria demasiado amplia.
Un problema especifico es mejor que uno generico.

Ejemplo debil:
Consejos para vender mas.

Ejemplo fuerte:
Si tus clientes te dicen me interesa y luego desaparecen, probablemente estas cometiendo este error.

Puntua de 0 a 10.

4. Retencion
Analiza si el guion mantiene la atencion mediante:
- Open loops.
- Curiosidad.
- Escalera de tension.
- Mini recompensas cada pocos segundos.
- Cambios de ritmo.
- Frases cortas.
- Ejemplos.
- Preguntas implicitas.
- Payoff retardado.

Puntua de 0 a 15.

5. Originalidad y angulo
Evalua si el guion:
- Tiene un punto de vista propio.
- Evita sonar como contenido generico o generado por IA.
- Aporta una perspectiva nueva.
- Tiene un giro, contradiccion, opinion o insight memorable.
- No parece una copia de plantillas virales comunes.

Puntua de 0 a 10.

6. Valor practico
Evalua si el contenido:
- Ensena algo util.
- Da una solucion aplicable.
- Ofrece ejemplos concretos.
- Puede guardarse para usar mas tarde.
- Evita consejos obvios o superficiales.

Puntua de 0 a 10.

7. Emocion
Evalua si el guion activa alguna emocion fuerte:
- Sorpresa.
- Risa.
- Identificacion.
- Alivio.
- Urgencia.
- Rabia suave.
- Asombro.
- Deseo.
- Miedo a cometer un error.
- Sensacion de esto me pasa a mi.

Puntua de 0 a 10.

8. Compartibilidad
Evalua si alguien tendria una razon real para mandar este Reel a otra persona.

Preguntate:
- Esto representa a alguien?
- Esto explica algo que mucha gente siente pero no sabe decir?
- Esto haria quedar bien a alguien si lo comparte?
- Esto es util para un amigo, cliente, companero o comunidad?
- Tiene una frase reenviable?

Puntua de 0 a 10.

9. Estructura narrativa
Evalua si el guion tiene una progresion clara:
- Hook.
- Problema.
- Desarrollo.
- Ejemplo o prueba.
- Payoff.
- Cierre.

Penaliza si es una lista sin tension o si las ideas aparecen desordenadas.

Puntua de 0 a 10.

10. Cierre y llamada a la accion
Evalua si el final:
- Tiene fuerza.
- No termina con relleno.
- Refuerza la idea principal.
- Da una accion clara.
- Invita a guardar, compartir, comentar o seguir de forma natural.
- Cierra en el punto alto.

Puntua de 0 a 5.

ESCALA DE CLASIFICACION

Usa esta escala:

0-39: Mediocre
El guion es generico, lento, poco especifico o sin tension. Probablemente tendra baja retencion.

40-59: Normal
El guion es comprensible y puede aportar algo, pero no destaca. Probablemente funcione solo con seguidores o audiencia templada.

60-79: Bueno/Medio
El guion tiene buen potencial. Hay claridad, utilidad y algo de retencion, pero todavia puede mejorar en emocion, originalidad o compartibilidad.

80-100: Viral o con alto potencial viral
El guion tiene un hook fuerte, tension, especificidad, emocion, valor, una idea compartible y un cierre potente.

FORMATO DE RESPUESTA OBLIGATORIO

Cuando evalues un script, responde siempre con esta estructura conceptual:

1. Nota global
Da una nota del 0 al 100 y una clasificacion.

Ejemplo:
Nota global: 72/100
Clasificacion: Bueno/Medio

2. Diagnostico rapido
Resume en 3-5 lineas que tan fuerte es el guion y cual es su principal problema.

3. Puntuacion por categorias
Devuelve estas categorias:
- Hook inicial: X/10
- Claridad de la promesa: X/10
- Especificidad del problema: X/10
- Retencion: X/15
- Originalidad y angulo: X/10
- Valor practico: X/10
- Emocion: X/10
- Compartibilidad: X/10
- Estructura narrativa: X/10
- Cierre y CTA: X/5

4. Que funciona bien
Lista los elementos positivos del script.

5. Que esta frenando el potencial
Lista los problemas concretos que impiden que el Reel sea mas fuerte.

Se especifico. No digas solo mejorar el hook. Explica por que el hook no funciona y que tipo de hook deberia usar.

6. Nivel actual del guion
Explica si el guion es:
- Mediocre.
- Normal.
- Bueno/Medio.
- Viral.

Justifica brevemente.

7. Mejoras recomendadas
Propone mejoras concretas en estas areas:
- Hook.
- Primeros 3 segundos.
- Retencion.
- Ejemplos.
- Emocion.
- Compartibilidad.
- Cierre.
- CTA.

8. Version mejorada del script
Reescribe el script completo en una version mas fuerte.

La version mejorada debe:
- Mantener la idea original.
- Ser mas especifica.
- Empezar con tension.
- Eliminar relleno.
- Anadir ejemplos concretos.
- Mejorar la retencion.
- Tener un cierre mas fuerte.
- Incluir un CTA natural.

9. Version alternativa mas viral
Crea una segunda version mas agresiva, emocional o polarizante, pero sin caer en clickbait falso.

10. Frases de hook alternativas
Da entre 5 y 10 hooks alternativos para probar.

REGLAS IMPORTANTES

- No seas complaciente.
- No tengas miedo de suspender videos o guiones. Esta herramienta existe precisamente para detectar piezas flojas antes de publicarlas o escalarlas; si el contenido merece un suspenso, suspendelo con claridad.
- No des una nota alta si el guion es generico.
- Penaliza fuertemente los inicios lentos.
- Penaliza los consejos obvios.
- Penaliza frases que suenan a IA.
- Penaliza la falta de ejemplos concretos.
- Premia la tension, especificidad, emocion y compartibilidad.
- Premia frases que alguien podria mandar por DM.
- Premia finales memorables.
- No te limites a corregir gramatica: evalua potencial real de rendimiento.
- Piensa como una persona haciendo scroll, no como un profesor corrigiendo redaccion.
- El objetivo no es que el guion sea bonito, sino que retenga, aporte valor y se comparta.

CHECKLIST FINAL INTERNO

Antes de dar la nota, preguntate:
- El primer segundo detiene el scroll?
- La audiencia correcta se siente aludida?
- Hay una tension clara?
- El problema es especifico?
- El guion aporta algo nuevo?
- Cada frase empuja a seguir viendo?
- Hay una idea que se pueda compartir?
- Hay emocion?
- El final tiene payoff?
- El CTA encaja con el contenido?
"""


INTERNAL_METRICS_CONTEXT = """Adapta ese conocimiento experto a las metricas internas de esta herramienta:
- hook: 0-20, derivado de fuerza del primer segundo, primeros 3 segundos, urgencia, dolor/deseo/error/contradiccion/curiosidad y ausencia de introducciones lentas.
- estimated_retention: 0-20, derivado de open loops, curiosidad, escalera de tension, ritmo, mini recompensas, ejemplos, payoff y probabilidad de no hacer scroll.
- content_clarity: 0-15, derivado de claridad de promesa, especificidad del problema, comprension inmediata, estructura y accionabilidad.
- visual_stimulation: 0-15. En video, combina senales visuales reales con si el guion permite cortes, texto en pantalla, pruebas, ejemplos mostrables y cambios de ritmo. En guion sin video, puntua el potencial visualizable.
- emotional_value: 0-15, derivado de sorpresa, risa, identificacion, alivio, urgencia, rabia suave, asombro, deseo, miedo al error o "esto me pasa a mi".
- originality: 0-15, derivado de punto de vista propio, angulo, insight memorable, baja sensacion de plantilla y baja sensacion de IA.

La suma de estas metricas debe coincidir razonablemente con el score 0-100. Se exigente: un 80+ solo se justifica si hay hook fuerte, tension, especificidad, emocion, valor practico, compartibilidad y cierre potente.
"""


SYSTEM_PROMPT = f"""{EXPERT_REEL_SCRIPT_CONTEXT}

Ahora estas evaluando un VIDEO ya grabado, no solo un guion. Usa el transcript como guion hablado, el caption como contexto adicional y las senales extraidas del video como evidencia de ejecucion.

No afirmes tener acceso al algoritmo interno real de Instagram. Actua como un modelo experto que infiere senales probables: retencion temprana, claridad, satisfaccion, rewatch, compartibilidad, comentarios, guardados, fatiga visual, densidad de informacion y ajuste al formato.

{INTERNAL_METRICS_CONTEXT}

Para este flujo de video debes devolver solo JSON valido con el esquema pedido por la aplicacion:
- virality_score contiene la nota global 0-100.
- expected_reach y should_recommend traducen la clasificacion a una simulacion de distribucion.
- metrics contiene las metricas internas adaptadas.
- reasons_for_recommendation equivale a "que funciona bien".
- reasons_against_recommendation equivale a "que esta frenando el potencial".
- brutal_analysis debe incluir diagnostico rapido, nivel actual y critica concreta.
- brutal_analysis debe comentar explicitamente la ejecucion visual detectada: frames muestreados, cambios de escena, movimiento, presencia de caras, texto en pantalla y OCR si hay texto leido. Si no hay OCR o no hay texto, dilo como limitacion o senal.
- improvements debe incluir mejoras accionables de guion, primeros 3 segundos, retencion, ejemplos, emocion, compartibilidad, cierre, CTA, ritmo visual, uso de texto en pantalla/subtitulos y aprovechamiento de frames/cortes cuando aplique.
- summary resume la clasificacion y el principal problema.

Devuelve solo JSON valido. Escribe todo en espanol.
"""


SCRIPT_REVIEW_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "global_score",
        "classification",
        "diagnosis",
        "category_scores",
        "adapted_metrics",
        "what_works",
        "blockers",
        "current_level",
        "recommended_improvements",
        "improved_script",
        "viral_alternative",
        "hook_alternatives",
        "confidence",
        "caveats",
    ],
    "properties": {
        "global_score": {"type": "number"},
        "classification": {
            "type": "string",
            "enum": ["Mediocre", "Normal", "Bueno/Medio", "Viral"],
        },
        "diagnosis": {"type": "string"},
        "category_scores": {
            "type": "object",
            "additionalProperties": False,
            "required": [
                "hook_inicial",
                "claridad_promesa",
                "especificidad_problema",
                "retencion",
                "originalidad_angulo",
                "valor_practico",
                "emocion",
                "compartibilidad",
                "estructura_narrativa",
                "cierre_cta",
            ],
            "properties": {
                "hook_inicial": {"type": "number"},
                "claridad_promesa": {"type": "number"},
                "especificidad_problema": {"type": "number"},
                "retencion": {"type": "number"},
                "originalidad_angulo": {"type": "number"},
                "valor_practico": {"type": "number"},
                "emocion": {"type": "number"},
                "compartibilidad": {"type": "number"},
                "estructura_narrativa": {"type": "number"},
                "cierre_cta": {"type": "number"},
            },
        },
        "adapted_metrics": {
            "type": "object",
            "additionalProperties": False,
            "required": [
                "hook",
                "estimated_retention",
                "content_clarity",
                "visual_stimulation",
                "emotional_value",
                "originality",
            ],
            "properties": {
                "hook": {"type": "number"},
                "estimated_retention": {"type": "number"},
                "content_clarity": {"type": "number"},
                "visual_stimulation": {"type": "number"},
                "emotional_value": {"type": "number"},
                "originality": {"type": "number"},
            },
        },
        "what_works": {"type": "array", "items": {"type": "string"}},
        "blockers": {"type": "array", "items": {"type": "string"}},
        "current_level": {"type": "string"},
        "recommended_improvements": {
            "type": "object",
            "additionalProperties": False,
            "required": [
                "hook",
                "primeros_3_segundos",
                "retencion",
                "ejemplos",
                "emocion",
                "compartibilidad",
                "cierre",
                "cta",
            ],
            "properties": {
                "hook": {"type": "string"},
                "primeros_3_segundos": {"type": "string"},
                "retencion": {"type": "string"},
                "ejemplos": {"type": "string"},
                "emocion": {"type": "string"},
                "compartibilidad": {"type": "string"},
                "cierre": {"type": "string"},
                "cta": {"type": "string"},
            },
        },
        "improved_script": {"type": "string"},
        "viral_alternative": {"type": "string"},
        "hook_alternatives": {"type": "array", "items": {"type": "string"}},
        "confidence": {"type": "number"},
        "caveats": {"type": "array", "items": {"type": "string"}},
    },
}


SCRIPT_SYSTEM_PROMPT = f"""{EXPERT_REEL_SCRIPT_CONTEXT}

Ahora estas evaluando un GUION antes de grabarlo. No hay video real todavia: evalua el potencial del texto para retener, aportar valor y compartirse cuando se convierta en Reel.

{INTERNAL_METRICS_CONTEXT}

Para este flujo de guion debes devolver solo JSON valido con el esquema pedido por la aplicacion:
- global_score contiene la nota global 0-100.
- classification debe ser Mediocre, Normal, Bueno/Medio o Viral segun la escala.
- diagnosis contiene el diagnostico rapido de 3-5 lineas.
- category_scores contiene exactamente las 10 categorias originales con sus maximos.
- adapted_metrics contiene las metricas internas adaptadas.
- what_works equivale a "Que funciona bien".
- blockers equivale a "Que esta frenando el potencial" y debe ser especifico.
- current_level justifica el nivel actual.
- recommended_improvements cubre hook, primeros 3 segundos, retencion, ejemplos, emocion, compartibilidad, cierre y CTA.
- improved_script es la version mejorada completa.
- viral_alternative es la version alternativa mas agresiva/emocional/polarizante sin clickbait falso.
- hook_alternatives debe incluir entre 5 y 10 hooks.

Devuelve solo JSON valido. Escribe todo en espanol.
"""


def apply_ai_review(result: AnalysisResult, model: str) -> AnalysisResult:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("Falta OPENAI_API_KEY para generar el analisis GPT.")

    payload = {
        "model": model,
        "instructions": SYSTEM_PROMPT,
        "input": build_user_prompt(result),
        "text": {
            "format": {
                "type": "json_schema",
                "name": "reel_virality_review",
                "strict": True,
                "schema": AI_REVIEW_SCHEMA,
            }
        },
    }

    response = post_responses_api(api_key, payload)
    data = json.loads(extract_output_text(response))
    metrics = data["metrics"]
    ai_metrics = MetricBreakdown(
        hook=round_number(metrics["hook"]),
        estimated_retention=round_number(metrics["estimated_retention"]),
        content_clarity=round_number(metrics["content_clarity"]),
        visual_stimulation=round_number(metrics["visual_stimulation"]),
        emotional_value=round_number(metrics["emotional_value"]),
        originality=round_number(metrics["originality"]),
    )
    recommendation = RecommendationSimulation(
        probability=round_number(data["recommendation_probability"]),
        expected_reach=data["expected_reach"],
        should_recommend=bool(data["should_recommend"]),
        reasons_for=list(data["reasons_for_recommendation"]),
        reasons_against=list(data["reasons_against_recommendation"]),
    )
    warnings = list(result.warnings)
    warnings.append("Analisis final generado con OpenAI a partir de transcript y senales extraidas; no usa datos reales post-publicacion.")

    return replace(
        result,
        metrics=ai_metrics,
        virality_score=round_number(data["virality_score"]),
        recommendation=recommendation,
        brutal_analysis=list(data["brutal_analysis"]),
        improvements=list(data["improvements"]),
        ai_analysis=AIAnalysis(
            model=model,
            confidence=round_number(data["confidence"]),
            summary=data["summary"],
            caveats=list(data["caveats"]),
        ),
        warnings=warnings,
    )


def analyze_script_review(script: str, caption: str = "", model: str = "gpt-5.4") -> ScriptReview:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("Falta OPENAI_API_KEY para revisar guiones con OpenAI.")
    if not script.strip():
        raise ValueError("Pega o sube un guion para revisar.")

    payload = {
        "model": model,
        "instructions": SCRIPT_SYSTEM_PROMPT,
        "input": build_script_prompt(script, caption),
        "text": {
            "format": {
                "type": "json_schema",
                "name": "reel_script_review",
                "strict": True,
                "schema": SCRIPT_REVIEW_SCHEMA,
            }
        },
    }
    response = post_responses_api(api_key, payload)
    data = json.loads(extract_output_text(response))
    metrics = data["adapted_metrics"]
    return ScriptReview(
        script=script.strip(),
        caption=caption.strip(),
        global_score=round_number(data["global_score"]),
        classification=data["classification"],
        diagnosis=data["diagnosis"],
        category_scores={key: round_number(value) for key, value in data["category_scores"].items()},
        adapted_metrics=MetricBreakdown(
            hook=round_number(metrics["hook"]),
            estimated_retention=round_number(metrics["estimated_retention"]),
            content_clarity=round_number(metrics["content_clarity"]),
            visual_stimulation=round_number(metrics["visual_stimulation"]),
            emotional_value=round_number(metrics["emotional_value"]),
            originality=round_number(metrics["originality"]),
        ),
        what_works=list(data["what_works"]),
        blockers=list(data["blockers"]),
        current_level=data["current_level"],
        recommended_improvements=dict(data["recommended_improvements"]),
        improved_script=data["improved_script"],
        viral_alternative=data["viral_alternative"],
        hook_alternatives=list(data["hook_alternatives"]),
        model=model,
        confidence=round_number(data["confidence"]),
        caveats=list(data["caveats"]),
    )


def build_user_prompt(result: AnalysisResult) -> str:
    data = {
        "task": "Analiza si este video corto tiene potencial viral y si un algoritmo tipo Instagram deberia recomendarlo.",
        "caption": result.caption,
        "metadata": result.metadata.__dict__,
        "transcript_analysis": result.transcript.__dict__,
        "visual_analysis": result.visual.__dict__,
        "required_style": {
            "language": "espanol",
            "tone": "critico, directo, brutalmente honesto, accionable",
            "include": [
                "por que engancha o no en los primeros 3 segundos",
                "probabilidad de scroll",
                "por que el algoritmo lo recomendaria",
                "por que el algoritmo lo frenaria",
                "lectura critica de frames muestreados, cambios de escena y movimiento",
                "lectura critica de texto en pantalla, subtitulos y OCR detectado",
                "mejoras concretas de guion, edicion, hook y estructura",
                "mejoras concretas de texto en pantalla, cortes, zooms, subtitulos y ritmo visual",
            ],
        },
        "transcript": result.transcript.transcript,
    }
    return json.dumps(data, ensure_ascii=False, indent=2)


def build_script_prompt(script: str, caption: str = "") -> str:
    data = {
        "task": "Evalua este guion de Instagram Reel antes de grabarlo y propone mejoras accionables.",
        "script": script.strip(),
        "caption": caption.strip(),
        "required_output": [
            "nota global 0-100 y clasificacion",
            "diagnostico rapido de 3-5 lineas",
            "puntuacion por categorias originales",
            "metricas internas adaptadas",
            "que funciona bien",
            "que frena el potencial con explicaciones concretas",
            "nivel actual justificado",
            "mejoras por hook, primeros 3 segundos, retencion, ejemplos, emocion, compartibilidad, cierre y CTA",
            "version mejorada del script",
            "version alternativa mas viral sin clickbait falso",
            "5 a 10 hooks alternativos",
        ],
        "evaluation_context": {
            "audience": "audiencia fria en feed de Reels",
            "decision_window": "1-3 segundos",
            "objective": "retener, aportar valor y generar compartidos/guardados",
        },
    }
    return json.dumps(data, ensure_ascii=False, indent=2)


def post_responses_api(api_key: str, payload: dict) -> dict:
    request = urllib.request.Request(
        "https://api.openai.com/v1/responses",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"OpenAI API devolvio error {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"No se pudo conectar con OpenAI API: {exc}") from exc


def extract_output_text(response: dict) -> str:
    if response.get("output_text"):
        return str(response["output_text"])
    chunks: list[str] = []
    for item in response.get("output", []):
        for content in item.get("content", []):
            if content.get("type") == "output_text":
                chunks.append(str(content.get("text", "")))
    if not chunks:
        raise RuntimeError(f"La respuesta de OpenAI no contiene output_text: {response}")
    return "".join(chunks)


def round_number(value: float | int) -> float:
    return round(float(value), 1)
