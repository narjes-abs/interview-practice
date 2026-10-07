"""The backend's public interface. The frontend imports from this module only.

Everything else in `backend/` is an implementation detail and may change freely.
"""

from interview_practice.backend.bootstrap import build_service
from interview_practice.backend.features.developer_settings.settings import (
    GUARDED_INPUTS,
    DeveloperSettings,
    Step,
)
from interview_practice.backend.features.interview.engine import TurnOutcome
from interview_practice.backend.features.interview.model import (
    Interview,
    InterviewStatus,
    Speaker,
    Turn,
)
from interview_practice.backend.features.interview.question_planning.planner import (
    QuestionPlanError,
)
from interview_practice.backend.features.interview_report.model import (
    INDICATORS,
    BriefReport,
    InterviewReport,
)
from interview_practice.backend.features.interview_setup.cv_reader import CVReadError
from interview_practice.backend.features.interview_setup.setup import (
    QUESTION_COUNT_RANGE,
    Friendliness,
    InputLimits,
    InterviewerRole,
    InterviewSetup,
    QuestionDifficulty,
    SeniorityLevel,
)
from interview_practice.backend.features.evaluation.comparison import Comparison
from interview_practice.backend.features.evaluation.question_planning_eval import (
    DEFAULT_EVALUATED_TECHNIQUES,
    CaseResult,
    DEFAULT_JUDGE,
    JUDGED_METRICS,
    METRICS,
    METRICS_VERSION,
    EvaluationRun,
)
from interview_practice.backend.practice_service import (
    EVALUATED_STEPS,
    START_STEPS,
    EvaluationUnavailable,
    PracticeService,
    ReportError,
    SetupRejected,
    StepPrompt,
)
from interview_practice.backend.shared.llm.client import LLMSettings
from interview_practice.backend.shared.llm.model_catalog import ModelInfo
from interview_practice.backend.shared.prompting.library import PromptError
from interview_practice.backend.shared.prompting.techniques import PromptTechnique

__all__ = [
    "DEFAULT_EVALUATED_TECHNIQUES",
    "DEFAULT_JUDGE",
    "EVALUATED_STEPS",
    "GUARDED_INPUTS",
    "INDICATORS",
    "JUDGED_METRICS",
    "METRICS",
    "METRICS_VERSION",
    "QUESTION_COUNT_RANGE",
    "START_STEPS",
    "BriefReport",
    "CVReadError",
    "CaseResult",
    "Comparison",
    "DeveloperSettings",
    "EvaluationRun",
    "EvaluationUnavailable",
    "Friendliness",
    "InputLimits",
    "Interview",
    "InterviewReport",
    "InterviewSetup",
    "InterviewStatus",
    "InterviewerRole",
    "LLMSettings",
    "ModelInfo",
    "PracticeService",
    "PromptError",
    "PromptTechnique",
    "QuestionDifficulty",
    "QuestionPlanError",
    "ReportError",
    "SeniorityLevel",
    "SetupRejected",
    "Speaker",
    "Step",
    "StepPrompt",
    "Turn",
    "TurnOutcome",
    "build_service",
]
