from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from pydantic import BaseModel
from .database import get_db
from .models import User, CareerPath
from .auth import get_current_user
from .ai_core import generate_career_roadmap

router = APIRouter(prefix="/career", tags=["career"])

class CareerRequest(BaseModel):
    current_role: str
    target_role: str

@router.post("/generate")
async def generate_career_path(
    request: CareerRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # 1. Generate Roadmap via AI
    ai_roadmap = await generate_career_roadmap(request.current_role, request.target_role)
    
    if not ai_roadmap:
        raise HTTPException(status_code=500, detail="Failed to generate career path")

    # 2. Save to Database
    new_path = CareerPath(
        user_id=current_user.id,
        current_role=request.current_role,
        target_role=request.target_role,
        roadmap=ai_roadmap
    )
    db.add(new_path)
    await db.commit()
    await db.refresh(new_path)

    return new_path

@router.get("/my-paths")
async def get_my_career_paths(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(CareerPath).where(CareerPath.user_id == current_user.id).order_by(CareerPath.created_at.desc())
    )
    return result.scalars().all()

@router.get("/{path_id}")
async def get_career_path(
    path_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(CareerPath).where(CareerPath.id == path_id)
    )
    career_path = result.scalar_one_or_none()
    
    if not career_path:
        raise HTTPException(status_code=404, detail="Career path not found")
        
    # Optional: Check ownership
    if career_path.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to view this path")
        
    return career_path
