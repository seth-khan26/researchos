import re

from app.agents.base import AgentResult, ResearchAgent


class CitationCheckerAgent(ResearchAgent):
    name = "citation_checker"

    async def execute(self, state, report_content: str) -> AgentResult:
        system = (
            "You are a citation integrity auditor. Check that citation markers in a research "
            "report actually correspond to real sources and support the claims they are cited for."
        )
        sources_list = "\n".join(
            f"[{i+1}] {s.get('url', '')} - {s.get('title', '')}"
            for i, s in enumerate(state.sources[:20])
        )
        user = f"""Review this research report for citation integrity.

Available sources:
{sources_list}

Report excerpt (first 3000 chars):
{report_content[:3000]}

Check:
1. Are all citation markers [N] referencing real sources from the list?
2. Are there factual claims without citations?
3. Are there any fabricated references?

Respond as JSON:
{{
  "valid_citations": [1, 2, 3],
  "missing_citations": ["list of uncited factual claims"],
  "invalid_citations": [99],
  "citation_coverage": 0.0-1.0,
  "notes": "summary of issues found"
}}
"""
        try:
            data = await self.call_llm_json(system, user, max_tokens=1024)
            return AgentResult(success=True, data=data)
        except Exception as e:
            return AgentResult(success=False, error=str(e))
