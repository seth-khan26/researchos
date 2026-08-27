from app.agents.base import AgentResult, ResearchAgent


FORMAT_INSTRUCTIONS = {
    "report": "Write a comprehensive research report with sections for each dimension.",
    "executive_summary": "Write a concise executive summary (1-2 pages) with key findings and recommendations.",
    "technical_comparison": "Write a technical comparison table followed by analysis.",
    "recommendation": "Write a recommendation document focused on a clear conclusion and action items.",
}


class SynthesisAgent(ResearchAgent):
    name = "synthesizer"

    async def execute(self, state) -> AgentResult:
        evidence_text = self._format_evidence(state)
        verified_claims_text = self._format_verified_claims(state)
        format_instruction = FORMAT_INSTRUCTIONS.get(state.output_format, FORMAT_INSTRUCTIONS["report"])

        system = (
            "You are a senior research analyst. Synthesize verified evidence into a professional "
            "research report. Every factual claim must be supported by evidence. Use citation "
            "markers [1], [2], etc. to reference sources. Do not fabricate information."
        )
        user = f"""Research Question: {state.question}

Research Dimensions Covered:
{chr(10).join(f'- {d}' for d in state.dimensions)}

Verified Claims:
{verified_claims_text}

Evidence Summary:
{evidence_text}

Format: {format_instruction}

Write the research report in Markdown. Include:
1. Executive Summary (2-3 sentences)
2. A section for each research dimension
3. Key Findings
4. Conclusion/Recommendation
5. Sources section at the end with [N] Reference format

Use citation markers [N] inline throughout the report to cite specific sources.
Sources available: {self._format_sources_list(state)}
"""
        try:
            content = await self.call_llm(system, user, temperature=0.2, max_tokens=6000)
            return AgentResult(success=True, data=content)
        except Exception as e:
            return AgentResult(success=False, error=str(e))

    def _format_evidence(self, state) -> str:
        items = []
        for i, e in enumerate(state.evidence_claims[:40], 1):
            items.append(
                f"[{i}] {e.get('claim', '')} "
                f"(Source: {e.get('source_domain', 'unknown')}, "
                f"confidence: {e.get('confidence', 0):.0%})\n"
                f"   Evidence: {e.get('excerpt', '')[:300]}"
            )
        return "\n\n".join(items) or "No evidence collected"

    def _format_verified_claims(self, state) -> str:
        items = []
        for c in state.verified_claims:
            verdict_emoji = {"confirmed": "✓", "qualified": "~", "contradicted": "✗"}.get(
                c.get("verdict", ""), "?"
            )
            items.append(
                f"{verdict_emoji} {c.get('claim', '')} "
                f"[{c.get('verdict', 'unverified')}, {c.get('confidence', 0):.0%}]"
                + (f"\n  Note: {c.get('contradiction')}" if c.get("contradiction") else "")
            )
        return "\n".join(items) or "No claims verified"

    def _format_sources_list(self, state) -> str:
        sources = []
        for i, s in enumerate(state.sources[:20], 1):
            sources.append(f"[{i}] {s.get('title', s.get('url', ''))} ({s.get('domain', '')})")
        return "\n".join(sources)
