from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.research import Report
from app.schemas.research import ReportOut

router = APIRouter(prefix="/api/research", tags=["reports"])


@router.get("/{research_id}/report", response_model=ReportOut)
async def get_report(research_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Report).where(Report.research_id == research_id)
    )
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="Report not ready yet")
    return report
