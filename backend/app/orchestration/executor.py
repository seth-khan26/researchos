import asyncio
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.citation_checker import CitationCheckerAgent
from app.agents.extractor import EvidenceExtractionAgent
from app.agents.fact_checker import FactCheckerAgent
from app.agents.planner import PlannerAgent
from app.agents.researcher import WebResearchAgent
from app.agents.strategist import SearchStrategistAgent
from app.agents.synthesizer import SynthesisAgent
from app.core.redis_client import publish_event
from app.models.research import (
    AgentRun,
    Claim,
    Evidence,
    Report,
    ReportCitation,
    ResearchProject,
    ResearchTask,
    Source,
)
from app.orchestration.state import LiveResearchState

MAX_CONCURRENT = 3


class ResearchExecutor:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.planner = PlannerAgent()
        self.strategist = SearchStrategistAgent()
        self.researcher = WebResearchAgent()
        self.extractor = EvidenceExtractionAgent()
        self.fact_checker = FactCheckerAgent()
        self.synthesizer = SynthesisAgent()
        self.citation_checker = CitationCheckerAgent()

    async def run(self, project: ResearchProject) -> None:
        state = LiveResearchState(
            research_id=project.id,
            question=project.question,
            context=project.context,
            depth=project.depth,
            output_format=project.output_format,
        )

        try:
            await self._set_status(project, "running")
            await self._emit(project.id, "research.started", {"question": project.question})

            # Phase 1: Planning (10%)
            await self._run_planning(project, state)

            # Phase 2: Research (10-60%)
            await self._run_research_phase(project, state)

            # Phase 3: Fact checking (60-75%)
            await self._run_fact_checking(project, state)

            # Phase 4: Synthesis (75-90%)
            await self._run_synthesis(project, state)

            # Phase 5: Citation check (90-100%)
            await self._run_citation_check(project, state)

            await self._set_status(project, "completed", progress=100)
            await self._emit(project.id, "research.completed", {})

        except Exception as e:
            await self._set_status(project, "failed")
            await self._emit(project.id, "research.failed", {"error": str(e)})
            raise

    # --- Phase runners ---

    async def _run_planning(self, project: ResearchProject, state: LiveResearchState) -> None:
        run = await self._start_agent_run(project.id, "planner")
        await self._emit(project.id, "planner.started", {})

        result = await self.planner.execute(state)

        if not result.success:
            await self._finish_agent_run(run, "failed", error=result.error)
            raise RuntimeError(f"Planner failed: {result.error}")

        plan = result.data
        state.title = plan.title
        state.dimensions = [d["dimension"] for d in plan.dimensions]

        # Persist tasks
        for i, dim in enumerate(plan.dimensions):
            task = ResearchTask(
                research_id=project.id,
                dimension=dim["dimension"],
                description=dim["description"],
                order=i,
                status="pending",
            )
            self.db.add(task)

        project.title = plan.title
        await self.db.commit()
        await self._finish_agent_run(run, "completed")
        await self._set_progress(project, 10)
        await self._emit(project.id, "planner.completed", {
            "title": plan.title,
            "dimensions": state.dimensions,
        })

    async def _run_research_phase(self, project: ResearchProject, state: LiveResearchState) -> None:
        dimensions = await self._get_tasks(project.id)
        sem = asyncio.Semaphore(MAX_CONCURRENT)
        total = len(dimensions)

        async def research_dimension(idx: int, task) -> None:
            async with sem:
                await self._research_single_dimension(project, state, task, idx, total)

        await asyncio.gather(*[research_dimension(i, t) for i, t in enumerate(dimensions)])

    async def _research_single_dimension(
        self, project: ResearchProject, state: LiveResearchState, task, idx: int, total: int
    ) -> None:
        dimension = task.dimension
        description = task.description

        # Strategy
        strategy_run = await self._start_agent_run(project.id, "strategist")
        await self._emit(project.id, "research_task.started", {"dimension": dimension})

        strat_result = await self.strategist.execute(state, dimension, description)
        if not strat_result.success:
            await self._finish_agent_run(strategy_run, "failed", error=strat_result.error)
            return

        await self._finish_agent_run(strategy_run, "completed")
        queries = strat_result.data.queries

        # Research
        research_run = await self._start_agent_run(project.id, "researcher")
        await self._emit(project.id, "researcher.started", {
            "dimension": dimension,
            "queries": len(queries),
        })

        res_result = await self.researcher.execute(state, queries, dimension)
        if not res_result.success:
            await self._finish_agent_run(research_run, "failed")
            return

        pages = res_result.data["pages"]
        await self._finish_agent_run(research_run, "completed", metadata={
            "sources_found": res_result.data["sources_found"],
            "sources_fetched": len(pages),
            "queries": queries,
        })

        # Persist sources
        source_map: dict[str, str] = {}
        for page in pages:
            src = Source(
                research_id=project.id,
                url=page["url"],
                title=page["title"],
                domain=page["domain"],
                source_type=page["source_type"],
                content_hash=page["content_hash"],
            )
            self.db.add(src)
            await self.db.flush()
            source_map[page["url"]] = src.id
            state.sources.append({"url": page["url"], "title": page["title"], "domain": page["domain"]})
            await self._emit(project.id, "source.discovered", {
                "title": page["title"],
                "domain": page["domain"],
                "url": page["url"],
            })

        # Evidence extraction (concurrent per page)
        extract_run = await self._start_agent_run(project.id, "extractor")
        await self._emit(project.id, "extractor.started", {"dimension": dimension, "pages": len(pages)})

        extract_tasks = [self.extractor.execute(state, page, dimension) for page in pages[:6]]
        extract_results = await asyncio.gather(*extract_tasks, return_exceptions=True)

        for page, ex_result in zip(pages[:6], extract_results):
            if isinstance(ex_result, Exception) or not ex_result.success:
                continue
            src_id = source_map.get(page["url"])
            for item in ex_result.data:
                ev = Evidence(
                    research_id=project.id,
                    source_id=src_id,
                    claim=item.claim,
                    excerpt=item.excerpt,
                    relevance_score=item.relevance_score,
                    confidence=item.confidence,
                )
                self.db.add(ev)
                state.evidence_claims.append({
                    "claim": item.claim,
                    "excerpt": item.excerpt,
                    "confidence": item.confidence,
                    "relevance_score": item.relevance_score,
                    "source_domain": page["domain"],
                    "source_id": src_id,
                    "source_ids": [src_id] if src_id else [],
                })
                await self._emit(project.id, "evidence.extracted", {"claim": item.claim[:120]})

        await self.db.commit()
        await self._finish_agent_run(extract_run, "completed")

        progress = 10 + int((idx + 1) / max(len(state.dimensions), 1) * 50)
        await self._set_progress(project, progress)
        await self._emit(project.id, "research_task.completed", {"dimension": dimension})

        task.status = "completed"
        task.completed_at = datetime.now(timezone.utc)
        await self.db.commit()

    async def _run_fact_checking(self, project: ResearchProject, state: LiveResearchState) -> None:
        run = await self._start_agent_run(project.id, "fact_checker")
        await self._emit(project.id, "fact_check.started", {"claims": len(state.evidence_claims)})

        result = await self.fact_checker.execute(state)
        if result.success:
            for vc in result.data:
                state.verified_claims.append(vc.model_dump())
                cl = Claim(
                    research_id=project.id,
                    claim=vc.claim,
                    verified=vc.verdict in ("confirmed", "qualified"),
                    confidence=vc.confidence,
                    verdict=vc.verdict,
                    contradiction=vc.contradiction,
                    supporting_source_ids=vc.supporting_source_ids,
                )
                self.db.add(cl)

        await self.db.commit()
        await self._finish_agent_run(run, "completed")
        await self._set_progress(project, 75)
        await self._emit(project.id, "fact_check.completed", {"verified": len(state.verified_claims)})

    async def _run_synthesis(self, project: ResearchProject, state: LiveResearchState) -> None:
        run = await self._start_agent_run(project.id, "synthesizer")
        await self._emit(project.id, "synthesis.started", {})

        result = await self.synthesizer.execute(state)
        if not result.success:
            await self._finish_agent_run(run, "failed", error=result.error)
            raise RuntimeError(f"Synthesis failed: {result.error}")

        state.report_content = result.data
        await self._finish_agent_run(run, "completed")
        await self._set_progress(project, 90)
        await self._emit(project.id, "synthesis.completed", {})

    async def _run_citation_check(self, project: ResearchProject, state: LiveResearchState) -> None:
        run = await self._start_agent_run(project.id, "citation_checker")
        result = await self.citation_checker.execute(state, state.report_content)

        citation_coverage = 0.85
        if result.success and result.data:
            citation_coverage = result.data.get("citation_coverage", 0.85)

        await self._finish_agent_run(run, "completed")

        quality_score = self._calculate_quality(state, citation_coverage)

        report = Report(
            research_id=project.id,
            content=state.report_content,
            format=state.output_format,
            quality_score=quality_score["overall"],
            source_quality=quality_score["source_quality"],
            evidence_coverage=quality_score["evidence_coverage"],
            claim_verification=quality_score["claim_verification"],
            citation_coverage=citation_coverage,
        )
        self.db.add(report)
        await self.db.flush()

        for i, src in enumerate(state.sources[:20], 1):
            citation = ReportCitation(
                report_id=report.id,
                source_id=None,
                citation_number=i,
                citation_text=f"{src.get('title', src.get('url', ''))} - {src.get('domain', '')}",
            )
            self.db.add(citation)

        await self.db.commit()
        await self._emit(project.id, "report.completed", {"quality": quality_score["overall"]})

    # --- Helpers ---

    def _calculate_quality(self, state: LiveResearchState, citation_coverage: float) -> dict:
        n_sources = len(state.sources)
        n_evidence = len(state.evidence_claims)
        n_verified = len(state.verified_claims)
        n_confirmed = sum(1 for c in state.verified_claims if c.get("verdict") in ("confirmed", "qualified"))

        source_quality = min(1.0, n_sources / 10)
        evidence_coverage = min(1.0, n_evidence / 20)
        claim_verification = (n_confirmed / max(n_verified, 1)) if n_verified > 0 else 0.5
        overall = (source_quality + evidence_coverage + claim_verification + citation_coverage) / 4

        return {
            "overall": round(overall, 3),
            "source_quality": round(source_quality, 3),
            "evidence_coverage": round(evidence_coverage, 3),
            "claim_verification": round(claim_verification, 3),
        }

    async def _get_tasks(self, research_id: str) -> list:
        from sqlalchemy import select
        result = await self.db.execute(
            select(ResearchTask)
            .where(ResearchTask.research_id == research_id)
            .order_by(ResearchTask.order)
        )
        return result.scalars().all()

    async def _set_status(self, project: ResearchProject, status: str, progress: int | None = None) -> None:
        project.status = status
        if progress is not None:
            project.progress = progress
        if status == "completed":
            project.completed_at = datetime.now(timezone.utc)
        await self.db.commit()

    async def _set_progress(self, project: ResearchProject, progress: int) -> None:
        project.progress = progress
        await self.db.commit()
        await self._emit(project.id, "progress.updated", {"progress": progress})

    async def _emit(self, research_id: str, event_type: str, data: dict[str, Any]) -> None:
        try:
            await publish_event(research_id, {"type": event_type, "research_id": research_id, **data})
        except Exception:
            pass  # Never let event publishing kill the research

    async def _start_agent_run(self, research_id: str, agent_type: str) -> AgentRun:
        run = AgentRun(
            research_id=research_id,
            agent_type=agent_type,
            status="running",
            started_at=datetime.now(timezone.utc),
        )
        self.db.add(run)
        await self.db.flush()
        await self._emit(research_id, f"{agent_type}.started", {"agent": agent_type})
        return run

    async def _finish_agent_run(
        self,
        run: AgentRun,
        status: str,
        error: str | None = None,
        metadata: dict | None = None,
    ) -> None:
        run.status = status
        run.completed_at = datetime.now(timezone.utc)
        run.error = error
        if metadata:
            run.metadata_ = metadata
        await self.db.commit()
        await self._emit(run.research_id, f"{run.agent_type}.{status}", {"agent": run.agent_type})
