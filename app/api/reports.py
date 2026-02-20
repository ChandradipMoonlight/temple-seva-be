"""Reports API endpoints"""
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.task import TaskType
from app.models.user import User
from app.services.auth_service import get_current_user
from app.services.queue_publisher import queue_publisher
from app.services.task_service import task_service

router = APIRouter(prefix="/reports", tags=["reports"])


@router.post("/generate")
async def generate_report(
    start_date: str = Query(...),
    end_date: str = Query(...),
    report_type: str = Query("income_tax"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Generate Excel report (async)"""
    # Create task
    task = await task_service.create_task(
        db=db,
        temple_id=current_user.temple_id,
        task_type=TaskType.EXCEL_GENERATION.value,
        initial_data={
            "start_date": start_date,
            "end_date": end_date,
            "report_type": report_type,
        },
    )

    # Queue Excel generation
    task_data = {
        "task_id": task.id,
        "temple_id": current_user.temple_id,
        "start_date": start_date,
        "end_date": end_date,
        "report_type": report_type,
    }
    
    # Add volunteer_id if it's a volunteer report
    if report_type == "volunteer_report":
        task_data["volunteer_id"] = current_user.id
    
    await queue_publisher.publish_task(
        task_type="excel_generation",
        task_data=task_data,
    )

    return {"task_id": task.id, "status": "queued", "message": "Report generation started"}


@router.get("/{task_id}/status")
async def get_report_status(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get report generation status"""
    task = await task_service.get_task(db, task_id)
    if not task or task.temple_id != current_user.temple_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    return {
        "task_id": task.id,
        "status": task.status,
        "progress": task.progress,
        "result_data": task.result_data,
        "error_message": task.error_message,
        "created_at": task.created_at,
        "updated_at": task.updated_at,
        "completed_at": task.completed_at,
    }


@router.get("/{task_id}/download")
async def download_report(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Download generated report"""
    task = await task_service.get_task(db, task_id)
    if not task or task.temple_id != current_user.temple_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    if task.status != "completed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Report not ready yet"
        )

    file_url = task.result_data.get("file_url") if task.result_data else None
    if not file_url:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Report file not found"
        )

    return {"file_url": file_url, "download_url": file_url}
