"""Agent implementations."""

from .general_agent import GeneralAgent
from .deep_search_agent import DeepSearchAgent
from .deep_search_v2 import DeepSearchV2Agent
from .section_writer import SectionWriterAgent
from .deep_research_v3 import DeepResearchV3Agent

__all__ = [
    "GeneralAgent",
    "DeepSearchAgent",
    "DeepSearchV2Agent",
    "SectionWriterAgent",
    "DeepResearchV3Agent",
]

try:
    from .deep_research import (
        DeepResearchOrchestrator,
        ResearchReport,
        ResearchPlan,
        ResearchSection,
    )
except ImportError:
    DeepResearchOrchestrator = None
    ResearchReport = None
    ResearchPlan = None
    ResearchSection = None
else:
    __all__.extend(
        [
            "DeepResearchOrchestrator",
            "ResearchReport",
            "ResearchPlan",
            "ResearchSection",
        ]
    )
