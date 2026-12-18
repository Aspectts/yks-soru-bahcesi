"""Quiz management router."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Optional
from datetime import datetime, timedelta

from backend.database.database import get_db
from backend.database.models import (
    Question, Quiz, Attempt, WrongNotebook, Topic, Subject,
)

router = APIRouter()


@router.post("/api/quizzes/start")
def start_quiz(payload: dict, db: Session = Depends(get_db)):
    """
    Start a new quiz.
    Body: { subject_id, topic_id(opt), difficulty(opt), count(default 10),
            mode(opt), exclude_ids(opt: list of question ids to skip) }
    """
    try:
        subject_id = payload.get("subject_id")
        topic_id = payload.get("topic_id")
        difficulty = payload.get("difficulty")
        count = payload.get("count", 10)
        mode = payload.get("mode", "normal")
        exclude_ids = payload.get("exclude_ids", [])

        if not subject_id:
            return {"success": False, "error": "subject_id zorunlu"}

        # Build question query
        query = db.query(Question).join(Topic).filter(Topic.subject_id == subject_id)
        if topic_id:
            query = query.filter(Question.topic_id == topic_id)
        if difficulty and difficulty != "all":
            query = query.filter(Question.difficulty == difficulty)

        # Exclude already-seen questions in this session
        if exclude_ids:
            query = query.filter(~Question.id.in_(exclude_ids))

        # For "unseen_first" mode: prioritize questions never attempted
        if mode == "unseen_first":
            attempted_ids = [
                a.question_id for a in db.query(Attempt.question_id).distinct().all()
            ]
            # Try unseen first
            unseen_query = query.filter(~Question.id.in_(attempted_ids))
            unseen_count = unseen_query.count()
            if unseen_count >= count:
                questions = unseen_query.order_by(func.random()).limit(count).all()
            else:
                # Mix unseen + seen
                unseen_qs = unseen_query.all()
                remaining = count - len(unseen_qs)
                seen_query = query.filter(Question.id.in_(attempted_ids))
                seen_qs = seen_query.order_by(func.random()).limit(remaining).all()
                questions = unseen_qs + seen_qs
        else:
            questions = query.order_by(func.random()).limit(count).all()

        if not questions:
            return {"success": False, "error": "Bu kriterlere uygun soru bulunamadı", "all_seen": True}

        # Create quiz
        quiz = Quiz(
            subject_id=subject_id,
            topic_id=topic_id,
            quiz_type=mode,
            started_at=datetime.utcnow(),
            total_questions=len(questions),
            correct_count=0,
            wrong_count=0,
        )
        db.add(quiz)
        db.commit()
        db.refresh(quiz)

        return {
            "success": True,
            "data": {
                "quiz": quiz.to_dict(),
                "questions": [q.to_dict() for q in questions],
            },
        }
    except Exception as e:
        db.rollback()
        return {"success": False, "error": str(e)}


@router.post("/api/quizzes/{quiz_id}/answer")
def answer_question(quiz_id: int, payload: dict, db: Session = Depends(get_db)):
    """
    Submit an answer for a quiz question.
    Body: { question_id, selected_option, time_spent }
    """
    try:
        quiz = db.query(Quiz).filter(Quiz.id == quiz_id).first()
        if not quiz:
            return {"success": False, "error": "Quiz bulunamadı"}

        question_id = payload.get("question_id")
        selected_option = payload.get("selected_option", "")
        time_spent = payload.get("time_spent", 0)

        question = db.query(Question).filter(Question.id == question_id).first()
        if not question:
            return {"success": False, "error": "Soru bulunamadı"}

        is_correct = selected_option.upper() == question.correct_option.upper()

        # Create attempt
        attempt = Attempt(
            quiz_id=quiz_id,
            question_id=question_id,
            selected_option=selected_option,
            is_correct=is_correct,
            time_spent_seconds=time_spent,
            attempted_at=datetime.utcnow(),
        )
        db.add(attempt)

        # Update quiz counts
        if is_correct:
            quiz.correct_count = (quiz.correct_count or 0) + 1
        else:
            quiz.wrong_count = (quiz.wrong_count or 0) + 1
            # Add to wrong notebook
            db.flush()  # get attempt.id
            wrong_entry = WrongNotebook(
                question_id=question_id,
                attempt_id=attempt.id,
                review_count=0,
                next_review_at=datetime.utcnow() + timedelta(days=1),
                mastered=False,
                added_at=datetime.utcnow(),
            )
            db.add(wrong_entry)

        db.commit()
        db.refresh(attempt)

        return {
            "success": True,
            "data": {
                "is_correct": is_correct,
                "correct_option": question.correct_option,
                "explanation": question.explanation,
                "attempt": attempt.to_dict(),
            },
        }
    except Exception as e:
        db.rollback()
        return {"success": False, "error": str(e)}


@router.get("/api/quizzes/{quiz_id}/result")
def get_quiz_result(quiz_id: int, db: Session = Depends(get_db)):
    """Get quiz result with all attempts."""
    try:
        quiz = db.query(Quiz).filter(Quiz.id == quiz_id).first()
        if not quiz:
            return {"success": False, "error": "Quiz bulunamadı"}

        # Mark finished if not already
        if not quiz.finished_at:
            quiz.finished_at = datetime.utcnow()
            db.commit()

        attempts = db.query(Attempt).filter(Attempt.quiz_id == quiz_id).all()
        attempts_data = []
        for a in attempts:
            q = db.query(Question).filter(Question.id == a.question_id).first()
            attempts_data.append({
                **a.to_dict(),
                "question": q.to_dict() if q else None,
            })

        return {
            "success": True,
            "data": {
                "quiz": quiz.to_dict(),
                "attempts": attempts_data,
            },
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


@router.get("/api/quizzes/history")
def quiz_history(db: Session = Depends(get_db)):
    """Get last 50 quizzes."""
    try:
        quizzes = (
            db.query(Quiz)
            .order_by(Quiz.started_at.desc())
            .limit(50)
            .all()
        )
        result = []
        for quiz in quizzes:
            subject = db.query(Subject).filter(Subject.id == quiz.subject_id).first()
            topic = None
            if quiz.topic_id:
                topic = db.query(Topic).filter(Topic.id == quiz.topic_id).first()
            result.append({
                **quiz.to_dict(),
                "subject_name": subject.name if subject else None,
                "topic_name": topic.name if topic else None,
            })
        return {"success": True, "data": result}
    except Exception as e:
        return {"success": False, "error": str(e)}
