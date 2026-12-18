"""Load questions from JSON files in data/ directory into the database."""

import os
import json
import glob
from sqlalchemy.orm import Session

from backend.database.models import Question, Topic, Subject
from backend.database.database import SessionLocal


DIFFICULTY_MAP = {
    "kolay": 1,
    "orta": 2,
    "zor": 3,
}

# Map folder names to subject names
FOLDER_SUBJECT_MAP = {
    "biyoloji": "Biyoloji",
    "matematik": "Matematik",
}


def load_questions_from_json():
    """Scan data/biyoloji/ and data/matematik/ for JSON files and load into DB."""
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    data_dir = os.path.join(base_dir, "data")

    if not os.path.exists(data_dir):
        return {"loaded": 0, "skipped": 0, "errors": []}

    db = SessionLocal()
    loaded = 0
    skipped = 0
    errors = []

    try:
        for folder_name, subject_name in FOLDER_SUBJECT_MAP.items():
            folder_path = os.path.join(data_dir, folder_name)
            if not os.path.exists(folder_path):
                continue

            # Find or create subject
            subject = db.query(Subject).filter(Subject.name == subject_name).first()
            if not subject:
                subject = Subject(name=subject_name)
                db.add(subject)
                db.flush()

            # Scan all JSON files in the folder
            json_files = glob.glob(os.path.join(folder_path, "*.json"))
            for json_file in json_files:
                try:
                    with open(json_file, "r", encoding="utf-8") as f:
                        data = json.load(f)

                    # Handle both single object and list
                    if isinstance(data, dict):
                        items = [data]
                    elif isinstance(data, list):
                        items = data
                    else:
                        continue

                    for item in items:
                        try:
                            source_id = item.get("id")
                            if source_id:
                                exists = (
                                    db.query(Question)
                                    .filter(Question.source_id == source_id)
                                    .first()
                                )
                                if exists:
                                    skipped += 1
                                    continue

                            # Find or create topic
                            topic_name = item.get("konu", "Genel")
                            topic = (
                                db.query(Topic)
                                .filter(
                                    Topic.subject_id == subject.id,
                                    Topic.name == topic_name,
                                )
                                .first()
                            )
                            if not topic:
                                topic = Topic(
                                    subject_id=subject.id,
                                    name=topic_name,
                                    description=topic_name,
                                )
                                db.add(topic)
                                db.flush()

                            # Map difficulty
                            seviye = (item.get("seviye") or "orta").lower()
                            difficulty = DIFFICULTY_MAP.get(seviye, 2)

                            # Map fields
                            question = Question(
                                topic_id=topic.id,
                                question_text=item.get("soru", ""),
                                question_image=item.get("gorsel"),
                                correct_option=item.get("cevap", ""),
                                options=item.get("siklar", []),
                                explanation=item.get("biyologNotu") or item.get("aciklama", ""),
                                difficulty=difficulty,
                                source_pdf=item.get("kaynak", ""),
                                source_id=source_id,
                            )
                            db.add(question)
                            loaded += 1
                        except Exception as item_err:
                            errors.append(f"Item error in {json_file}: {str(item_err)}")

                except Exception as file_err:
                    errors.append(f"File error {json_file}: {str(file_err)}")

        db.commit()
    except Exception as e:
        db.rollback()
        errors.append(f"General error: {str(e)}")
    finally:
        db.close()

    return {"loaded": loaded, "skipped": skipped, "errors": errors}
