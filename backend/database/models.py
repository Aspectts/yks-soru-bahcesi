"""SQLAlchemy ORM models for YKS Study System."""

from sqlalchemy import (
    Column, Integer, String, Text, Boolean, DateTime, Float,
    ForeignKey, Enum as SAEnum, JSON, create_engine
)
from sqlalchemy.orm import declarative_base, relationship
from datetime import datetime
import enum

Base = declarative_base()


class QuizType(str, enum.Enum):
    normal = "normal"
    review = "review"
    reinforcement = "reinforcement"


class Subject(Base):
    __tablename__ = "subjects"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False, unique=True)
    icon = Column(String(50), nullable=True)

    topics = relationship("Topic", back_populates="subject", cascade="all, delete-orphan")
    quizzes = relationship("Quiz", back_populates="subject")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "icon": self.icon,
        }


class Topic(Base):
    __tablename__ = "topics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    subject_id = Column(Integer, ForeignKey("subjects.id"), nullable=False)
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)

    subject = relationship("Subject", back_populates="topics")
    questions = relationship("Question", back_populates="topic", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "subject_id": self.subject_id,
            "name": self.name,
            "description": self.description,
        }


class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    topic_id = Column(Integer, ForeignKey("topics.id"), nullable=False)
    question_text = Column(Text, nullable=False)
    question_image = Column(String(500), nullable=True)
    correct_option = Column(String(5), nullable=False)
    options = Column(JSON, nullable=False)
    explanation = Column(Text, nullable=True)
    difficulty = Column(Integer, default=1)  # 1=Kolay, 2=Orta, 3=Zor
    source_pdf = Column(String(300), nullable=True)
    source_id = Column(String(100), nullable=True, unique=True)  # For duplicate detection
    created_at = Column(DateTime, default=datetime.utcnow)

    topic = relationship("Topic", back_populates="questions")
    attempts = relationship("Attempt", back_populates="question")
    wrong_entries = relationship("WrongNotebook", back_populates="question")

    def to_dict(self):
        return {
            "id": self.id,
            "topic_id": self.topic_id,
            "question_text": self.question_text,
            "question_image": self.question_image,
            "correct_option": self.correct_option,
            "options": self.options,
            "explanation": self.explanation,
            "difficulty": self.difficulty,
            "source_pdf": self.source_pdf,
            "source_id": self.source_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Quiz(Base):
    __tablename__ = "quizzes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    subject_id = Column(Integer, ForeignKey("subjects.id"), nullable=False)
    topic_id = Column(Integer, ForeignKey("topics.id"), nullable=True)
    quiz_type = Column(String(20), default="normal")  # normal, review, reinforcement
    started_at = Column(DateTime, default=datetime.utcnow)
    finished_at = Column(DateTime, nullable=True)
    total_questions = Column(Integer, default=0)
    correct_count = Column(Integer, default=0)
    wrong_count = Column(Integer, default=0)

    subject = relationship("Subject", back_populates="quizzes")
    topic = relationship("Topic")
    attempts = relationship("Attempt", back_populates="quiz", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "subject_id": self.subject_id,
            "topic_id": self.topic_id,
            "quiz_type": self.quiz_type,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "finished_at": self.finished_at.isoformat() if self.finished_at else None,
            "total_questions": self.total_questions,
            "correct_count": self.correct_count,
            "wrong_count": self.wrong_count,
        }


class Attempt(Base):
    __tablename__ = "attempts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    quiz_id = Column(Integer, ForeignKey("quizzes.id"), nullable=False)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=False)
    selected_option = Column(String(5), nullable=False)
    is_correct = Column(Boolean, default=False)
    time_spent_seconds = Column(Integer, default=0)
    attempted_at = Column(DateTime, default=datetime.utcnow)

    quiz = relationship("Quiz", back_populates="attempts")
    question = relationship("Question", back_populates="attempts")

    def to_dict(self):
        return {
            "id": self.id,
            "quiz_id": self.quiz_id,
            "question_id": self.question_id,
            "selected_option": self.selected_option,
            "is_correct": self.is_correct,
            "time_spent_seconds": self.time_spent_seconds,
            "attempted_at": self.attempted_at.isoformat() if self.attempted_at else None,
        }


class WrongNotebook(Base):
    __tablename__ = "wrong_notebook"

    id = Column(Integer, primary_key=True, autoincrement=True)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=False)
    attempt_id = Column(Integer, ForeignKey("attempts.id"), nullable=False)
    review_count = Column(Integer, default=0)
    next_review_at = Column(DateTime, nullable=True)
    mastered = Column(Boolean, default=False)
    added_at = Column(DateTime, default=datetime.utcnow)

    question = relationship("Question", back_populates="wrong_entries")
    attempt = relationship("Attempt")

    def to_dict(self):
        return {
            "id": self.id,
            "question_id": self.question_id,
            "attempt_id": self.attempt_id,
            "review_count": self.review_count,
            "next_review_at": self.next_review_at.isoformat() if self.next_review_at else None,
            "mastered": self.mastered,
            "added_at": self.added_at.isoformat() if self.added_at else None,
        }
