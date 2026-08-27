from app.agents.base import AgentResult, ResearchAgent
from app.schemas.research import ExtractedEvidence, PageEvidence


class EvidenceExtractionAgent(ResearchAgent):
    name = "extractor"

    async def execute(self, state, page: dict, dimension: str) -> AgentResult:
        system = (
            "You are an evidence extraction specialist. Extract factual claims and their "
            "supporting evidence from a webpage. Focus on specific, verifiable facts, numbers, "
            "and comparisons relevant to the research question. Avoid generic statements."
        )
        user = f"""Research question: {state.question}
Research dimension: {dimension}

Webpage: {page['title']}
URL: {page['url']}

Content:
{page['text'][:8000]}

Extract up to 5 specific, factual claims from this page that are relevant to the research question.
Each claim should be:
- A single, specific, verifiable statement
- Supported by a direct quote or excerpt from the text
- Relevant to the dimension being researched

Respond as JSON:
{{
  "items": [
    {{
      "claim": "specific factual claim",
      "excerpt": "direct quote or close paraphrase supporting the claim",
      "confidence": 0.0-1.0,
      "relevance_score": 0.0-1.0
    }}
  ]
}}

If the page has no relevant information, return {{"items": []}}.
"""
        try:
            data = await self.call_llm_json(system, user, max_tokens=2048)
            result = PageEvidence(**data)
            # Filter low-relevance items
            items = [i for i in result.items if i.relevance_score >= 0.4]
            return AgentResult(success=True, data=items)
        except Exception as e:
            return AgentResult(success=False, error=str(e))
