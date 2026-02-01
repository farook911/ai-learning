from sqlalchemy import Column, Integer, String, Text, Boolean, ForeignKey, DateTime, JSON, Enum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from .database import Base

class UserRole(str, enum.Enum):
    ADMIN = "admin"
    TRAINER = "trainer"
    LEARNER = "learner"

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    role = Column(Enum(UserRole), default=UserRole.LEARNER)
    created_at = Column(DateTime, default=datetime.utcnow)

    courses_created = relationship("Course", back_populates="trainer")
    career_paths = relationship("CareerPath", back_populates="user")

class Course(Base):
    __tablename__ = "courses"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True, nullable=False)
    description = Column(Text)
    trainer_id = Column(Integer, ForeignKey("users.id"))
    is_published = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    trainer = relationship("User", back_populates="courses_created")
    modules = relationship("Module", back_populates="course", cascade="all, delete-orphan")

class Module(Base):
    __tablename__ = "modules"

    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, ForeignKey("courses.id"))
    title = Column(String, nullable=False)
    content_text = Column(Text) # Could be markdown or HTML
    order_index = Column(Integer, default=0)

    course = relationship("Course", back_populates="modules")
    quizzes = relationship("Quiz", back_populates="module", cascade="all, delete-orphan")

class Quiz(Base):
    __tablename__ = "quizzes"

    id = Column(Integer, primary_key=True, index=True)
    module_id = Column(Integer, ForeignKey("modules.id"))
    questions = Column(JSON) # List of {question, options, correct_index}
    created_at = Column(DateTime, default=datetime.utcnow)

    module = relationship("Module", back_populates="quizzes")

class CareerPath(Base):
    __tablename__ = "career_paths"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    current_role = Column(String, nullable=False)
    target_role = Column(String, nullable=False)
    roadmap = Column(JSON) # Generated plan
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="career_paths")

class CourseProgress(Base):
    __tablename__ = "course_progress"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    course_id = Column(Integer, ForeignKey("courses.id"))
    completed_module_ids = Column(JSON, default=[]) # List of module INDICES (integers)
    last_accessed_module_index = Column(Integer, default=0)
    quiz_scores = Column(JSON, default={}) # Map of "modIdx-qIdx" -> score or boolean
    transcript = Column(JSON, default=[]) # List of {role, content}
    updated_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User")
    course = relationship("Course")
