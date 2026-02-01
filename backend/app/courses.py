from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from .database import get_db
from .models import User, Course, Module, Quiz, UserRole, CourseProgress
from .auth import get_current_user
from .ai_core import generate_course_from_document
import logging
from datetime import datetime

# PDF Extraction
import pypdf
import io

router = APIRouter(prefix="/courses", tags=["courses"])
logger = logging.getLogger(__name__)

def extract_text_from_file(file_content: bytes, filename: str) -> str:
    if filename.endswith(".pdf"):
        try:
            pdf_reader = pypdf.PdfReader(io.BytesIO(file_content))
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
            return text
        except Exception as e:
            logger.error(f"Error reading PDF: {e}")
            raise HTTPException(status_code=400, detail="Invalid PDF file")
    else:
        # Assume text-based (txt, md)
        try:
            return file_content.decode("utf-8")
        except UnicodeDecodeError:
             raise HTTPException(status_code=400, detail="File encoding must be UTF-8")

@router.post("/upload")
async def upload_course_document(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # 1. Permission Check (Optional: Allow only trainers/admin)
    if current_user.role not in [UserRole.TRAINER, UserRole.ADMIN]:
        raise HTTPException(status_code=403, detail="Only Trainers can create courses")

    # 2. Read and Extract Text
    content = await file.read()
    text_content = extract_text_from_file(content, file.filename)
    
    if len(text_content.strip()) < 50:
         raise HTTPException(status_code=400, detail="Document content is too short")

    # 3. AI Generation
    # Note: This is a synchronous blocking call if not carefully managed. 
    # For MVP, we await the result directly. In production, use Celery/BackgroundTasks.
    ai_result = await generate_course_from_document(text_content)
    
    if not ai_result:
        raise HTTPException(status_code=500, detail="AI failed to generate course structure")

    # 4. Save to Database
    # Create Course
    new_course = Course(
        title=ai_result.get("course_title", "Untitled Course"),
        description=f"Target Audience: {ai_result.get('target_audience', 'General')}",
        trainer_id=current_user.id,
        is_published=False
    )
    db.add(new_course)
    await db.flush() # Get ID

    # Create Modules and Quizzes
    for mod_data in ai_result.get("modules", []):
        new_module = Module(
            course_id=new_course.id,
            title=mod_data.get("title", "Untitled Module"),
            content_text=mod_data.get("content_summary", ""),
            order_index=0 # Logic to increment could be added
        )
        db.add(new_module)
        await db.flush()

        # Quiz
        quiz_data = mod_data.get("quiz")
        if quiz_data:
            new_quiz = Quiz(
                module_id=new_module.id,
                questions=quiz_data.get("questions", [])
            )
            db.add(new_quiz)

    await db.commit()
    await db.refresh(new_course)

    return {
        "course_id": new_course.id,
        "title": new_course.title,
        "modules_count": len(ai_result.get("modules", [])),
        "message": "Course created successfully from document"
    }

@router.get("/my-courses")
async def get_my_courses(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Retrieve courses created by the user (if trainer) or all public courses (if learner behavior needed)
    # For now, let's show all available courses for simplicity, or filtered by creator
    
    # If TRAINER, show courses they created
    if current_user.role == UserRole.TRAINER:
        stmt = select(Course).where(Course.trainer_id == current_user.id)
    else:
        # If LEARNER, show all published courses (or just all for MVP)
        stmt = select(Course)

    result = await db.execute(stmt)
    courses = result.scalars().all()
    return courses

@router.get("/{course_id}")
async def get_course_details(
    course_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Fetch course with modules and quizzes
    # We use selectinload to eagerly load related data
    from sqlalchemy.orm import selectinload
    
    stmt = (
        select(Course)
        .options(
            selectinload(Course.modules).selectinload(Module.quizzes)
        )
        .where(Course.id == course_id)
    )
    result = await db.execute(stmt)
    course = result.scalar_one_or_none()
    
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
        
    return course

# -- LMS Progress Endpoints --

from pydantic import BaseModel
from typing import List

class ProgressUpdate(BaseModel):
    active_module_index: int
    completed_module_index: int = -1 # Optional: specific module completed
    transcript: List[dict] = [] # Optional: full chat history

@router.get("/{course_id}/progress")
async def get_course_progress(
    course_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Fetch existing progress
    stmt = select(CourseProgress).where(
        CourseProgress.course_id == course_id,
        CourseProgress.user_id == current_user.id
    )
    result = await db.execute(stmt)
    progress = result.scalar_one_or_none()

    if not progress:
        return {"active_module_index": 0, "completed_module_ids": [], "transcript": []}
    
    return {
        "active_module_index": progress.last_accessed_module_index,
        "completed_module_ids": progress.completed_module_ids,
        "transcript": progress.transcript or []
    }

@router.post("/{course_id}/progress")
async def update_course_progress(
    course_id: int,
    update_data: ProgressUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(CourseProgress).where(
        CourseProgress.course_id == course_id,
        CourseProgress.user_id == current_user.id
    )
    result = await db.execute(stmt)
    progress = result.scalar_one_or_none()

    if not progress:
        progress = CourseProgress(
            user_id=current_user.id,
            course_id=course_id,
            last_accessed_module_index=update_data.active_module_index,
            completed_module_ids=[],
            transcript=update_data.transcript
        )
        db.add(progress)
    else:
        progress.last_accessed_module_index = update_data.active_module_index
        if update_data.transcript:
            progress.transcript = update_data.transcript
    
    # Update completed list if provided
    if update_data.completed_module_index >= 0:
        current_list = list(progress.completed_module_ids) if progress.completed_module_ids else []
        if update_data.completed_module_index not in current_list:
            current_list.append(update_data.completed_module_index)
            progress.completed_module_ids = current_list # Trigger update
            
    progress.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(progress)
    
    return {"status": "success", "progress": {
        "active_module_index": progress.last_accessed_module_index,
        "completed_module_ids": progress.completed_module_ids
    }}
