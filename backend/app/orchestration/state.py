from dataclasses import dataclass, field
from typing import Any


@dataclass
class LiveResearchState:
    research_id: str
    question: str
    context: str | None
    depth: str
    output_format: str

    # Populated by planner
    title: str = ""
    dimensions: list[str] = field(default_factory=list)

    # Populated by researcher/extractor
    sources: list[dict[str, Any]] = field(default_factory=list)
    evidence_claims: list[dict[str, Any]] = field(default_factory=list)

    # Populated by fact checker
    verified_claims: list[dict[str, Any]] = field(default_factory=list)

    # Populated by synthesizer
    report_content: str = ""

    # Progress tracking
    current_phase: str = "planning"
    progress: int = 0
