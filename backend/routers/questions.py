"""Questions and subjects/topics CRUD router."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import Optional, List

from backend.database.database import get_db
from backend.database.models import Question, Subject, Topic

router = APIRouter()


@router.get("/api/subjects")
def list_subjects(db: Session = Depends(get_db)):
    """List all subjects."""
    try:
        subjects = db.query(Subject).all()
        return {"success": True, "data": [s.to_dict() for s in subjects]}
    except Exception as e:
        return {"success": False, "error": str(e)}


@router.get("/api/topics")
def list_topics(
    subject_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
):
    """List topics, optionally filtered by subject_id."""
    try:
        query = db.query(Topic)
        if subject_id is not None:
            query = query.filter(Topic.subject_id == subject_id)
        topics = query.all()
        return {"success": True, "data": [t.to_dict() for t in topics]}
    except Exception as e:
        return {"success": False, "error": str(e)}


@router.get("/api/questions")
def list_questions(
    subject_id: Optional[int] = Query(None),
    topic_id: Optional[int] = Query(None),
    difficulty: Optional[int] = Query(None),
    db: Session = Depends(get_db),
):
    """List questions with optional filters."""
    try:
        query = db.query(Question)
        if topic_id is not None:
            query = query.filter(Question.topic_id == topic_id)
        elif subject_id is not None:
            topic_ids = [
                t.id for t in db.query(Topic).filter(Topic.subject_id == subject_id).all()
            ]
            if topic_ids:
                query = query.filter(Question.topic_id.in_(topic_ids))
            else:
                return {"success": True, "data": []}
        if difficulty is not None:
            query = query.filter(Question.difficulty == difficulty)
        questions = query.all()
        return {"success": True, "data": [q.to_dict() for q in questions]}
    except Exception as e:
        return {"success": False, "error": str(e)}


@router.get("/api/questions/{question_id}")
def get_question(question_id: int, db: Session = Depends(get_db)):
    """Get a single question by ID."""
    try:
        question = db.query(Question).filter(Question.id == question_id).first()
        if not question:
            return {"success": False, "error": "Soru bulunamadı"}
        return {"success": True, "data": question.to_dict()}
    except Exception as e:
        return {"success": False, "error": str(e)}


@router.post("/api/questions/bulk")
def bulk_create_questions(payload: dict, db: Session = Depends(get_db)):
    """
    Bulk-create questions.
    Body: { "subject_name": "Matematik", "topic_name": "Denklemler", "questions": [...] }
    """
    try:
        subject_name = payload.get("subject_name", "")
        topic_name = payload.get("topic_name", "")
        questions_data = payload.get("questions", [])

        if not subject_name or not topic_name:
            return {"success": False, "error": "subject_name ve topic_name zorunlu"}

        # Find or create subject
        subject = db.query(Subject).filter(Subject.name == subject_name).first()
        if not subject:
            subject = Subject(name=subject_name)
            db.add(subject)
            db.flush()

        # Find or create topic
        topic = db.query(Topic).filter(
            Topic.subject_id == subject.id,
            Topic.name == topic_name,
        ).first()
        if not topic:
            topic = Topic(subject_id=subject.id, name=topic_name, description=topic_name)
            db.add(topic)
            db.flush()

        created = 0
        for q in questions_data:
            source_id = q.get("id") or q.get("source_id")
            if source_id:
                exists = db.query(Question).filter(Question.source_id == source_id).first()
                if exists:
                    continue

            question = Question(
                topic_id=topic.id,
                question_text=q.get("question_text", q.get("soru", "")),
                question_image=q.get("question_image", q.get("gorsel")),
                correct_option=q.get("correct_option", q.get("cevap", "")),
                options=q.get("options", q.get("siklar", [])),
                explanation=q.get("explanation", q.get("biyologNotu", q.get("aciklama", ""))),
                difficulty=q.get("difficulty", 1),
                source_pdf=q.get("source_pdf", q.get("kaynak", "")),
                source_id=source_id,
            )
            db.add(question)
            created += 1

        db.commit()
        return {"success": True, "data": {"created": created}}
    except Exception as e:
        db.rollback()
        return {"success": False, "error": str(e)}
