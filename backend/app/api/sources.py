from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.research import Evidence, Source
from app.schemas.research import EvidenceOut, SourceOut

router = APIRouter(prefix="/api/research", tags=["sources"])


@router.get("/{research_id}/sources", response_model=list[SourceOut])
async def get_sources(research_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Source)
        .where(Source.research_id == research_id)
        .order_by(Source.relevance_score.desc())
    )
    return result.scalars().all()


@router.get("/{research_id}/evidence", response_model=list[EvidenceOut])
async def get_evidence(research_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Evidence)
        .where(Evidence.research_id == research_id)
        .order_by(Evidence.confidence.desc())
    )
    return result.scalars().all()
