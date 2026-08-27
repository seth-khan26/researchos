import asyncio

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.models.research import ResearchProject
from app.orchestration.executor import ResearchExecutor
from app.schemas.research import ResearchCreateRequest, ResearchDetailOut, ResearchProjectOut

router = APIRouter(prefix="/api/research", tags=["research"])


@router.get("", response_model=list[ResearchProjectOut])
async def list_research(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(ResearchProject).order_by(ResearchProject.created_at.desc()).limit(50)
    )
    return result.scalars().all()


@router.post("", response_model=ResearchProjectOut, status_code=201)
async def create_research(
    body: ResearchCreateRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    project = ResearchProject(
        title=body.question[:100] + ("..." if len(body.question) > 100 else ""),
        question=body.question,
        context=body.context,
        depth=body.depth,
        output_format=body.output_format,
        sources_config={"sources": body.sources},
        status="pending",
        progress=0,
    )
    db.add(project)
    await db.commit()
    await db.refresh(project)

    background_tasks.add_task(_run_research_background, project.id)
    return project


@router.get("/{research_id}", response_model=ResearchDetailOut)
async def get_research(research_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(ResearchProject)
        .where(ResearchProject.id == research_id)
        .options(
            selectinload(ResearchProject.tasks),
            selectinload(ResearchProject.agent_runs),
            selectinload(ResearchProject.sources),
            selectinload(ResearchProject.evidence),
            selectinload(ResearchProject.claims),
            selectinload(ResearchProject.report),
        )
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Research not found")
    return project


@router.delete("/{research_id}", status_code=204)
async def delete_research(research_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ResearchProject).where(ResearchProject.id == research_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Research not found")
    await db.delete(project)
    await db.commit()


async def _run_research_background(research_id: str) -> None:
    from app.core.database import AsyncSessionLocal

    async with AsyncSessionLocal() as db:
        result = await db.execute(select(ResearchProject).where(ResearchProject.id == research_id))
        project = result.scalar_one_or_none()
        if not project:
            return
        executor = ResearchExecutor(db)
        await executor.run(project)
