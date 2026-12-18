"""Database initialization and seed data."""

from backend.database.models import Base, Subject, Topic
from backend.database.database import engine, SessionLocal


SEED_DATA = {
    "Matematik": {
        "icon": "📐",
        "topics": [
            "Temel İşlemler", "Sayı Basamakları", "Bölünebilme", "EBOB-EKOK",
            "Kesirler", "Rasyonel Sayılar", "Üslü Sayılar", "Köklü Sayılar",
            "Çarpanlara Ayırma", "Denklemler", "Eşitsizlikler", "Mutlak Değer",
            "Fonksiyonlar", "Polinomlar", "Permütasyon-Kombinasyon", "Olasılık",
            "İstatistik", "Trigonometri", "Logaritma",
        ],
    },
    "Biyoloji": {
        "icon": "🧬",
        "topics": [
            "Yaşam Bilimi Biyoloji", "Hücre ve Organeller",
            "Canlıların Sınıflandırılması", "Hücre Bölünmeleri",
            "Kalıtım", "Ekosistem Ekolojisi",
        ],
    },
}


def init_database():
    """Create all tables."""
    Base.metadata.create_all(bind=engine)


def seed_database():
    """Insert seed subjects and topics if they don't already exist."""
    db = SessionLocal()
    try:
        for subject_name, info in SEED_DATA.items():
            existing = db.query(Subject).filter(Subject.name == subject_name).first()
            if existing:
                continue
            subject = Subject(name=subject_name, icon=info["icon"])
            db.add(subject)
            db.flush()

            for topic_name in info["topics"]:
                topic = Topic(
                    subject_id=subject.id,
                    name=topic_name,
                    description=topic_name,
                )
                db.add(topic)

        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def init_and_seed():
    """Initialize database and seed data."""
    init_database()
    seed_database()
