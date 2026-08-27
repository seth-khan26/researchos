from app.agents.base import AgentResult, ResearchAgent
from app.schemas.research import ResearchPlan


class PlannerAgent(ResearchAgent):
    name = "planner"

    async def execute(self, state) -> AgentResult:
        depth_guidance = {
            "quick": "2-3 dimensions, 2-3 queries each",
            "standard": "4-5 dimensions, 3-4 queries each",
            "deep": "6-8 dimensions, 4-6 queries each",
        }.get(state.depth, "4-5 dimensions, 3-4 queries each")

        system = (
            "You are a senior research planner. Your job is to decompose a complex research "
            "question into distinct research dimensions that, when investigated, will produce a "
            "comprehensive answer. Each dimension should be clearly different from the others."
        )
        user = f"""Research question: {state.question}

Context: {state.context or 'No additional context provided'}
Depth: {state.depth} ({depth_guidance})

Produce a research plan as JSON:
{{
  "title": "short descriptive title for this research",
  "dimensions": [
    {{"dimension": "Name", "description": "What to investigate in this dimension"}}
  ],
  "required_evidence": ["list of key facts that must be found"],
  "estimated_queries": 15
}}

Make each dimension clearly distinct. Dimensions should cover different aspects like:
architecture, performance/scalability, reliability, operational complexity, cost, ecosystem, etc.
"""
        try:
            data = await self.call_llm_json(system, user)
            plan = ResearchPlan(**data)
            return AgentResult(success=True, data=plan)
        except Exception as e:
            return AgentResult(success=False, error=str(e))
