from openai import AsyncOpenAI
import os
import json
import typing_extensions as typing

# Configure OpenAI
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
client = AsyncOpenAI(api_key=OPENAI_API_KEY)

# Define schemas for structured output
class Question(typing.TypedDict):
    question_text: str
    options: list[str]
    correct_option_index: int

class Quiz(typing.TypedDict):
    questions: list[Question]

class Module(typing.TypedDict):
    title: str
    content_summary: str
    quiz: Quiz

class CourseStructure(typing.TypedDict):
    course_title: str
    target_audience: str
    modules: list[Module]

async def generate_course_from_document(document_text: str) -> CourseStructure:
    """
    Generates a structured course with modules and quizzes from raw document text.
    """
    
    prompt = f"""
    You are an expert Instructional Designer and AI Course Creator.
    Your task is to convert the following raw document text into a structured learning course.

    Input Text:
    {document_text[:30000]}  # Limit context for now to avoid errors

    Requirements:
    1. Extract the main Course Title and Target Audience.
    2. Divide the content into logical Modules (at least 3, max 10).
    3. For each module, provide a 'content_summary' that covers the key points.
    4. For EACH module, generate a Quiz with exactly 5 multiple-choice questions.
    5. Each question must have 4 options and 1 correct answer index (0-3).

    Output Format:
    Return strictly valid JSON following this schema:
    {{
        "course_title": "string",
        "target_audience": "string",
        "modules": [
            {{
                "title": "string",
                "content_summary": "string",
                "quiz": {{
                    "questions": [
                        {{
                            "question_text": "string",
                            "options": ["opt1", "opt2", "opt3", "opt4"],
                            "correct_option_index": 0
                        }}
                    ]
                }}
            }}
        ]
    }}
    """
    
    # Using OpenAI with JSON mode
    response = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are an expert instructional designer. Return only valid JSON."},
            {"role": "user", "content": prompt}
        ],
        response_format={"type": "json_object"},
        temperature=0.7
    )
    
    try:
        return json.loads(response.choices[0].message.content)
    except json.JSONDecodeError:
        # Fallback or error handling
        print("Error decoding JSON from AI")
        return None

class CareerStep(typing.TypedDict):
    step_title: str
    description: str
    estimated_duration: str

class CareerRoadmap(typing.TypedDict):
    target_role: str
    roadmap_overview: str
    steps: list[CareerStep]

async def generate_career_roadmap(current_role: str, target_role: str) -> CareerRoadmap:
    """
    Generates a career roadmap provided a current and target role.
    """
    
    prompt = f"""
    Act as an Expert Career Coach.
    Create a step-by-step roadmap for a user to transition from their Current Role to a Target Role.

    Current Role: {current_role}
    Target Role: {target_role}

    Requirements:
    1. Provide a brief overview of the transition.
    2. Break down the journey into 3-7 actionable steps.
    3. For each step, provide a Title, Description, and Estimated Duration.

    Output Format (JSON):
    {{
        "target_role": "{target_role}",
        "roadmap_overview": "string",
        "steps": [
            {{
                "step_title": "string",
                "description": "string",
                "estimated_duration": "string"
            }}
        ]
    }}
    """
    
    response = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are an expert career coach. Return only valid JSON."},
            {"role": "user", "content": prompt}
        ],
        response_format={"type": "json_object"},
        temperature=0.7
    )
    
    try:
        return json.loads(response.choices[0].message.content)
    except json.JSONDecodeError:
        print("Error decoding JSON from AI")
        return None
