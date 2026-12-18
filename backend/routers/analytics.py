"""Analytics and wrong-notebook router."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta, date

from backend.database.database import get_db
from backend.database.models import (
    Attempt, Quiz, Question, Subject, Topic, WrongNotebook,
)

router = APIRouter()


def _calculate_streak(db: Session) -> int:
    """Calculate current study streak (consecutive days with at least one attempt)."""
    today = date.today()
    streak = 0

    # Check if today has attempts
    today_start = datetime(today.year, today.month, today.day)
    today_end = today_start + timedelta(days=1)
    today_count = (
        db.query(func.count(Attempt.id))
        .filter(Attempt.attempted_at >= today_start, Attempt.attempted_at < today_end)
        .scalar()
    )

    if today_count and today_count > 0:
        streak = 1
        check_date = today - timedelta(days=1)
    else:
        check_date = today - timedelta(days=1)
        # Check yesterday
        y_start = datetime(check_date.year, check_date.month, check_date.day)
        y_end = y_start + timedelta(days=1)
        y_count = (
            db.query(func.count(Attempt.id))
            .filter(Attempt.attempted_at >= y_start, Attempt.attempted_at < y_end)
            .scalar()
        )
        if not y_count or y_count == 0:
            return 0
        streak = 1
        check_date = check_date - timedelta(days=1)

    # Count consecutive previous days
    for _ in range(365):
        d_start = datetime(check_date.year, check_date.month, check_date.day)
        d_end = d_start + timedelta(days=1)
        d_count = (
            db.query(func.count(Attempt.id))
            .filter(Attempt.attempted_at >= d_start, Attempt.attempted_at < d_end)
            .scalar()
        )
        if not d_count or d_count == 0:
            break
        streak += 1
        check_date = check_date - timedelta(days=1)

    return streak


@router.get("/api/analytics/overview")
def analytics_overview(db: Session = Depends(get_db)):
    """Overall analytics overview."""
    try:
        total_solved = db.query(func.count(Attempt.id)).scalar() or 0
        correct_total = (
            db.query(func.count(Attempt.id))
            .filter(Attempt.is_correct == True)
            .scalar() or 0
        )
        correct_rate = round((correct_total / total_solved * 100), 1) if total_solved > 0 else 0

        today_start = datetime(
            date.today().year, date.today().month, date.today().day
        )
        today_count = (
            db.query(func.count(Attempt.id))
            .filter(Attempt.attempted_at >= today_start)
            .scalar() or 0
        )

        total_quizzes = db.query(func.count(Quiz.id)).scalar() or 0
        streak = _calculate_streak(db)

        return {
            "success": True,
            "data": {
                "total_questions_solved": total_solved,
                "correct_rate": correct_rate,
                "streak": streak,
                "today_count": today_count,
                "total_quizzes": total_quizzes,
            },
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


@router.get("/api/analytics/subjects/{subject_id}")
def analytics_subject(subject_id: int, db: Session = Depends(get_db)):
    """Per-subject analytics with topic breakdown."""
    try:
        subject = db.query(Subject).filter(Subject.id == subject_id).first()
        if not subject:
            return {"success": False, "error": "Ders bulunamadı"}

        topics = db.query(Topic).filter(Topic.subject_id == subject_id).all()
        topic_ids = [t.id for t in topics]
        question_ids = [
            q.id
            for q in db.query(Question.id).filter(Question.topic_id.in_(topic_ids)).all()
        ] if topic_ids else []

        total = 0
        correct = 0
        wrong = 0
        if question_ids:
            attempts = (
                db.query(Attempt)
                .filter(Attempt.question_id.in_(question_ids))
                .all()
            )
            total = len(attempts)
            correct = sum(1 for a in attempts if a.is_correct)
            wrong = total - correct

        topics_data = []
        for t in topics:
            t_question_ids = [
                q.id
                for q in db.query(Question.id).filter(Question.topic_id == t.id).all()
            ]
            t_total = 0
            t_correct = 0
            t_wrong = 0
            if t_question_ids:
                t_attempts = (
                    db.query(Attempt)
                    .filter(Attempt.question_id.in_(t_question_ids))
                    .all()
                )
                t_total = len(t_attempts)
                t_correct = sum(1 for a in t_attempts if a.is_correct)
                t_wrong = t_total - t_correct

            topics_data.append({
                "name": t.name,
                "total": t_total,
                "correct": t_correct,
                "wrong": t_wrong,
                "rate": round((t_correct / t_total * 100), 1) if t_total > 0 else 0,
            })

        return {
            "success": True,
            "data": {
                "subject_name": subject.name,
                "total": total,
                "correct": correct,
                "wrong": wrong,
                "rate": round((correct / total * 100), 1) if total > 0 else 0,
                "topics": topics_data,
            },
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


@router.get("/api/analytics/weekly")
def analytics_weekly(db: Session = Depends(get_db)):
    """Last 7 days of activity."""
    try:
        result = []
        today = date.today()
        for i in range(6, -1, -1):
            d = today - timedelta(days=i)
            d_start = datetime(d.year, d.month, d.day)
            d_end = d_start + timedelta(days=1)

            attempts = (
                db.query(Attempt)
                .filter(Attempt.attempted_at >= d_start, Attempt.attempted_at < d_end)
                .all()
            )
            count = len(attempts)
            correct_count = sum(1 for a in attempts if a.is_correct)

            result.append({
                "date": d.isoformat(),
                "count": count,
                "correct": correct_count,
                "wrong": count - correct_count,
            })

        return {"success": True, "data": result}
    except Exception as e:
        return {"success": False, "error": str(e)}


@router.get("/api/analytics/wrong-notebook")
def wrong_notebook(db: Session = Depends(get_db)):
    """Get all wrong notebook entries."""
    try:
        entries = (
            db.query(WrongNotebook)
            .filter(WrongNotebook.mastered == False)
            .order_by(WrongNotebook.added_at.desc())
            .all()
        )
        result = []
        for entry in entries:
            question = db.query(Question).filter(Question.id == entry.question_id).first()
            attempt = db.query(Attempt).filter(Attempt.id == entry.attempt_id).first()
            topic = None
            if question:
                topic = db.query(Topic).filter(Topic.id == question.topic_id).first()

            result.append({
                **entry.to_dict(),
                "question": question.to_dict() if question else None,
                "attempt_info": attempt.to_dict() if attempt else None,
                "topic_name": topic.name if topic else None,
            })

        return {"success": True, "data": result}
    except Exception as e:
        return {"success": False, "error": str(e)}


@router.post("/api/analytics/wrong-notebook/{entry_id}/review")
def review_wrong_entry(entry_id: int, db: Session = Depends(get_db)):
    """
    Mark a wrong-notebook entry as reviewed.
    Spaced repetition: 1 day, 3 days, 7 days, 14 days -> mastered.
    """
    try:
        entry = db.query(WrongNotebook).filter(WrongNotebook.id == entry_id).first()
        if not entry:
            return {"success": False, "error": "Kayıt bulunamadı"}

        entry.review_count += 1
        intervals = [1, 3, 7, 14]

        if entry.review_count >= len(intervals):
            entry.mastered = True
            entry.next_review_at = None
        else:
            days = intervals[entry.review_count]
            entry.next_review_at = datetime.utcnow() + timedelta(days=days)

        db.commit()
        return {"success": True, "data": entry.to_dict()}
    except Exception as e:
        db.rollback()
        return {"success": False, "error": str(e)}


@router.get("/api/analytics/reinforcement")
def reinforcement_questions(db: Session = Depends(get_db)):
    """Get questions due for review today."""
    try:
        now = datetime.utcnow()
        entries = (
            db.query(WrongNotebook)
            .filter(
                WrongNotebook.mastered == False,
                WrongNotebook.next_review_at <= now,
            )
            .all()
        )

        result = []
        for entry in entries:
            question = db.query(Question).filter(Question.id == entry.question_id).first()
            topic = None
            if question:
                topic = db.query(Topic).filter(Topic.id == question.topic_id).first()
            result.append({
                **entry.to_dict(),
                "question": question.to_dict() if question else None,
                "topic_name": topic.name if topic else None,
            })

        return {"success": True, "data": result}
    except Exception as e:
        return {"success": False, "error": str(e)}
