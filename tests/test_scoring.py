import unittest
from unittest.mock import patch

from reel_evaluator.ai_analysis import analyze_script_review, apply_ai_review
from reel_evaluator.analyzer import (
    analyze_transcript,
    score_duration,
    simulate_recommendation,
)
from reel_evaluator.models import (
    AnalysisResult,
    MetricBreakdown,
    RecommendationSimulation,
    VideoMetadata,
    VisualAnalysis,
)


class ScoringTests(unittest.TestCase):
    def test_strong_hook_scores_above_plain_intro(self) -> None:
        strong = analyze_transcript(
            "Nadie te cuenta este error brutal que destruye tus videos.",
            "",
            8,
        )
        weak = analyze_transcript("Hola soy Marta y hoy voy a hablar de videos.", "", 8)

        self.assertGreater(strong.hook_score, weak.hook_score)

    def test_short_form_duration_sweet_spot(self) -> None:
        self.assertEqual(score_duration(12), 1.0)
        self.assertLess(score_duration(75), score_duration(12))

    def test_recommendation_reasons_include_for_and_against(self) -> None:
        metrics = MetricBreakdown(
            hook=16,
            estimated_retention=9,
            content_clarity=12,
            visual_stimulation=6,
            emotional_value=8,
            originality=8,
        )
        metadata = VideoMetadata(18, 30, 1080, 1920, 540)

        result = simulate_recommendation(59, metrics, metadata)

        self.assertTrue(result.reasons_for)
        self.assertTrue(result.reasons_against)
        self.assertIn(result.expected_reach, {"Bajo", "Medio", "Alto", "Potencial viral"})

    @patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"})
    @patch("reel_evaluator.ai_analysis.post_responses_api")
    def test_ai_review_replaces_final_judgement(self, mock_post) -> None:
        mock_post.return_value = {
            "output_text": """
            {
              "virality_score": 72,
              "recommendation_probability": 68,
              "expected_reach": "Alto",
              "should_recommend": true,
              "metrics": {
                "hook": 16,
                "estimated_retention": 14,
                "content_clarity": 11,
                "visual_stimulation": 10,
                "emotional_value": 11,
                "originality": 10
              },
              "reasons_for_recommendation": ["hook claro"],
              "reasons_against_recommendation": ["visual mejorable"],
              "brutal_analysis": ["Buen inicio, pero falta prueba visual."],
              "improvements": ["Anade un giro visual en el segundo 2."],
              "summary": "Tiene potencial si mejora el dinamismo.",
              "confidence": 78,
              "caveats": ["Sin datos reales de retencion."]
            }
            """
        }
        transcript = analyze_transcript("Nadie te cuenta este error brutal.", "", 8)
        base = AnalysisResult(
            video_path="video.mp4",
            caption="",
            metadata=VideoMetadata(8, 30, 720, 1280, 240),
            transcript=transcript,
            visual=VisualAnalysis(8, 0.2, 0.4, 0.0, 0.0, 0.0, 0.2),
            metrics=MetricBreakdown(10, 10, 10, 5, 5, 5),
            virality_score=45,
            recommendation=RecommendationSimulation(40, "Medio", False, [], []),
            brutal_analysis=[],
            improvements=[],
        )

        reviewed = apply_ai_review(base, "gpt-test")

        self.assertEqual(reviewed.virality_score, 72)
        self.assertEqual(reviewed.recommendation.expected_reach, "Alto")
        self.assertIsNotNone(reviewed.ai_analysis)

    @patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"})
    @patch("reel_evaluator.ai_analysis.post_responses_api")
    def test_script_review_maps_prompt_response(self, mock_post) -> None:
        mock_post.return_value = {
            "output_text": """
            {
              "global_score": 74,
              "classification": "Bueno/Medio",
              "diagnosis": "El guion tiene una promesa clara, pero necesita mas tension y ejemplos.",
              "category_scores": {
                "hook_inicial": 8,
                "claridad_promesa": 8,
                "especificidad_problema": 7,
                "retencion": 10,
                "originalidad_angulo": 7,
                "valor_practico": 8,
                "emocion": 7,
                "compartibilidad": 7,
                "estructura_narrativa": 8,
                "cierre_cta": 4
              },
              "adapted_metrics": {
                "hook": 16,
                "estimated_retention": 13,
                "content_clarity": 12,
                "visual_stimulation": 10,
                "emotional_value": 11,
                "originality": 12
              },
              "what_works": ["El problema es reconocible."],
              "blockers": ["Falta un ejemplo concreto en la primera mitad."],
              "current_level": "Bueno/Medio: entendible y util, todavia poco memorable.",
              "recommended_improvements": {
                "hook": "Abre con una consecuencia concreta.",
                "primeros_3_segundos": "Muestra el error antes de explicar.",
                "retencion": "Deja un loop abierto hasta el final.",
                "ejemplos": "Incluye una frase real de cliente.",
                "emocion": "Sube el coste de ignorarlo.",
                "compartibilidad": "Anade una frase reenviable.",
                "cierre": "Cierra con payoff, no resumen.",
                "cta": "Pide guardar si le pasa."
              },
              "improved_script": "Si tus clientes dicen me interesa y desaparecen, no es falta de interes...",
              "viral_alternative": "Tus clientes no desaparecen: los estas dejando escapar...",
              "hook_alternatives": ["Si te dicen me interesa y luego nada, mira esto."],
              "confidence": 82,
              "caveats": ["Solo se evalua texto, no ejecucion visual."]
            }
            """
        }

        review = analyze_script_review("Hoy voy a hablar de ventas.", model="gpt-test")

        self.assertEqual(review.global_score, 74)
        self.assertEqual(review.classification, "Bueno/Medio")
        self.assertEqual(review.adapted_metrics.hook, 16)
        self.assertTrue(review.hook_alternatives)


if __name__ == "__main__":
    unittest.main()
