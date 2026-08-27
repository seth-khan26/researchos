import asyncio

from app.agents.base import AgentResult, ResearchAgent
from app.schemas.research import VerifiedClaim
from app.tools.web_search import search


class FactCheckerAgent(ResearchAgent):
    name = "fact_checker"

    async def execute(self, state) -> AgentResult:
        # Select top claims by confidence to verify
        claims = sorted(state.evidence_claims, key=lambda c: c.get("confidence", 0), reverse=True)
        top_claims = claims[:15]

        tasks = [self._verify_claim(state, c) for c in top_claims]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        verified = []
        for result in results:
            if isinstance(result, Exception) or not result:
                continue
            verified.append(result)

        return AgentResult(success=True, data=verified)

    async def _verify_claim(self, state, claim_data: dict) -> VerifiedClaim | None:
        claim_text = claim_data.get("claim", "")
        if not claim_text:
            return None

        # Search for confirming/contradicting evidence
        search_results = await search(f'"{claim_text[:80]}" verification OR source', max_results=4)
        snippets = "\n".join(
            f"- [{r.domain}]: {r.snippet[:300]}"
            for r in search_results[:4]
        )

        existing_sources = "\n".join(
            f"- {e.get('source_domain', '')}: {e.get('excerpt', '')[:200]}"
            for e in state.evidence_claims
            if e.get("claim") == claim_text
        )

        system = (
            "You are a fact-checker. Assess whether a claim is supported, qualified, "
            "contradicted, or unverifiable based on evidence."
        )
        user = f"""Claim to verify: {claim_text}

Existing supporting evidence:
{existing_sources or 'None'}

Additional search results:
{snippets or 'No additional results found'}

Assess this claim and respond as JSON:
{{
  "claim": "{claim_text}",
  "verdict": "confirmed|qualified|contradicted|unverified",
  "confidence": 0.0-1.0,
  "contradiction": "description of any contradiction found, or null",
  "supporting_source_ids": []
}}

Verdicts:
- confirmed: multiple independent sources agree
- qualified: true but with important caveats
- contradicted: evidence suggests the claim is wrong or misleading
- unverified: insufficient evidence to confirm or deny
"""
        try:
            data = await self.call_llm_json(system, user, max_tokens=1024)
            data["supporting_source_ids"] = claim_data.get("source_ids", [])
            return VerifiedClaim(**data)
        except Exception:
            return None
