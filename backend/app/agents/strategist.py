from app.agents.base import AgentResult, ResearchAgent
from app.schemas.research import SearchQueries


class SearchStrategistAgent(ResearchAgent):
    name = "strategist"

    async def execute(self, state, dimension: str, description: str) -> AgentResult:
        system = (
            "You are a search strategist. Convert a research dimension into high-quality search "
            "queries that will find authoritative, specific information. Prioritize official "
            "documentation, academic papers, and primary sources over blog posts."
        )
        n_queries = {"quick": 3, "standard": 4, "deep": 6}.get(state.depth, 4)
        user = f"""Research question: {state.question}
Research dimension: {dimension}
Dimension description: {description}

Generate {n_queries} targeted search queries for this dimension. Each query should find different information.
Prefer queries that find official documentation, benchmarks, and technical comparisons.

Respond as JSON:
{{
  "queries": ["query1", "query2", ...],
  "rationale": "brief explanation of the search strategy"
}}
"""
        try:
            data = await self.call_llm_json(system, user)
            result = SearchQueries(**data)
            return AgentResult(success=True, data=result)
        except Exception as e:
            return AgentResult(success=False, error=str(e))
