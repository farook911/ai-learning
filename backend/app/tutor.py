from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from .database import get_db
from .models import Course, Module, User
from .auth import get_current_user
import os

router = APIRouter(prefix="/tutor", tags=["tutor"])

@router.get("/context/{course_id}")
async def get_tutor_context(
    course_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Returns the system prompt context for the Vapi.ai Voice Agent.
    It compiles the course title, audience, and module content into a structured prompt.
    """
    # Fetch course with modules
    result = await db.execute(
        select(Course)
        .options(selectinload(Course.modules))
        .where(Course.id == course_id)
    )
    course = result.scalar_one_or_none()
    
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    # Build the System Prompt for the AI
    system_prompt = f"""
    You are an expert AI Tutor teaching the course: "{course.title}".
    Context: {course.description}.
    
    Here is the course material you need to teach:
    """
    
    for mod in course.modules:
        system_prompt += f"\n\nModule: {mod.title}\nContent: {mod.content_text}"
    
    system_prompt += """
    \n\nInstructions:
    1. Greeting: Welcome the student to the course.
    2. Teaching Style: Be engaging, ask questions, and test their understanding.
    3. Quiz: After explaining a concept, ask a quick question to verify they understood.
    4. Conciseness: Keep your responses brief (under 3 sentences) suitable for voice conversation.
    """

    # In a real Vapi integration, we might return a Vapi Assistant Config JSON.
    # For now, we return the context string that the Frontend will pass to Vapi (or Backend will use to provision).
    # Define tools for the AI to control the UI
    tools = [
        {
            "type": "function",
            "function": {
                "name": "setActiveModule",
                "description": "Call this function when you move on to teaching a specific module.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "moduleIndex": {
                            "type": "integer",
                            "description": "The index of the module (0-based) you are now teaching."
                        }
                    },
                    "required": ["moduleIndex"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "completeCourse",
                "description": "Call this when the user has finished all modules and is ready for the final exam."
            }
        }
    ]

    return {
        "course_title": course.title,
        "modules": [{"id": m.id, "title": m.title} for m in course.modules],
        "system_prompt": system_prompt,
        "tools": tools,
        "vapi_public_key": os.getenv("VAPI_PUBLIC_KEY", "your-vapi-public-key-placeholder")
    }
