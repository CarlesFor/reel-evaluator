from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class VideoMetadata:
    duration_seconds: float
    fps: float
    width: int
    height: int
    frame_count: int


@dataclass
class TranscriptAnalysis:
    transcript: str
    hook_text: str
    word_count: int
    words_per_minute: float
    emotional_word_count: int
    curiosity_word_count: int
    clarity_score: float
    hook_score: float
    storytelling_score: float
    warnings: list[str] = field(default_factory=list)


@dataclass
class VisualAnalysis:
    sampled_frames: int
    scene_change_rate: float
    motion_score: float
    face_presence_rate: float
    smile_presence_rate: float
    text_presence_rate: float
    stimulation_score: float
    ocr_text: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass
class MetricBreakdown:
    hook: float
    estimated_retention: float
    content_clarity: float
    visual_stimulation: float
    emotional_value: float
    originality: float


@dataclass
class RecommendationSimulation:
    probability: float
    expected_reach: str
    should_recommend: bool
    reasons_for: list[str]
    reasons_against: list[str]


@dataclass
class AIAnalysis:
    model: str
    confidence: float
    summary: str
    caveats: list[str]


@dataclass
class ScriptReview:
    script: str
    caption: str
    global_score: float
    classification: str
    diagnosis: str
    category_scores: dict[str, float]
    adapted_metrics: MetricBreakdown
    what_works: list[str]
    blockers: list[str]
    current_level: str
    recommended_improvements: dict[str, str]
    improved_script: str
    viral_alternative: str
    hook_alternatives: list[str]
    model: str
    confidence: float
    caveats: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class AnalysisResult:
    video_path: str
    caption: str
    metadata: VideoMetadata
    transcript: TranscriptAnalysis
    visual: VisualAnalysis
    metrics: MetricBreakdown
    virality_score: float
    recommendation: RecommendationSimulation
    brutal_analysis: list[str]
    improvements: list[str]
    ai_analysis: AIAnalysis | None = None
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
