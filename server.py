#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
YKS Çalışma Sistemi - Ana Backend Sunucusu (Python 3.9 Standard Library + SQLite)
Harici pip kütüphanesine ihtiyaç duymadan, yerel SQLite veritabanı ve REST API ile çalışır.
"""

import os
import sys
import json
import gzip
import random
import sqlite3
import threading
import traceback
import mimetypes
import urllib.parse
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from datetime import datetime, date, timedelta

DB_READY = threading.Event()
DB_INIT_ERROR = None

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)
from backend.services.math_generator import generate_basic_questions
from backend.services.turso_db import TursoConnection
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")
DATA_DIR = os.path.join(BASE_DIR, "data")
UPLOADS_DIR = os.path.join(BASE_DIR, "uploads")
DB_PATH = os.path.join(BASE_DIR, "yks_study.db")
TURSO_URL = os.environ.get("TURSO_DATABASE_URL", "").strip()
TURSO_TOKEN = os.environ.get("TURSO_AUTH_TOKEN", "").strip()

os.makedirs(UPLOADS_DIR, exist_ok=True)
os.makedirs(FRONTEND_DIR, exist_ok=True)

def get_db():
    if TURSO_URL and TURSO_TOKEN:
        return TursoConnection(TURSO_URL, TURSO_TOKEN)
    conn = sqlite3.connect(DB_PATH, timeout=30.0)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    
    # 1. Dersler (Subjects)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS subjects (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        slug TEXT UNIQUE NOT NULL,
        icon TEXT NOT NULL,
        description TEXT
    )''')
    
    # 2. Konular (Topics)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS topics (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        subject_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        slug TEXT NOT NULL,
        FOREIGN KEY(subject_id) REFERENCES subjects(id),
        UNIQUE(subject_id, name)
    )''')
    
    # 3. Sorular (Questions)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS questions (
        id TEXT PRIMARY KEY,
        subject_id INTEGER NOT NULL,
        topic_id INTEGER NOT NULL,
        question_text TEXT NOT NULL,
        question_image TEXT,
        options_json TEXT NOT NULL,
        correct_option TEXT NOT NULL,
        explanation TEXT,
        difficulty TEXT DEFAULT 'Orta',
        source TEXT DEFAULT 'YKS',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(subject_id) REFERENCES subjects(id),
        FOREIGN KEY(topic_id) REFERENCES topics(id)
    )''')
    
    # 4. Sınav Oturumları (Quizzes)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS quizzes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        subject_id INTEGER,
        topic_id INTEGER,
        mode TEXT DEFAULT 'standard',
        started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        completed_at TIMESTAMP,
        total_questions INTEGER DEFAULT 0,
        correct_count INTEGER DEFAULT 0,
        wrong_count INTEGER DEFAULT 0,
        time_spent_seconds INTEGER DEFAULT 0,
        FOREIGN KEY(subject_id) REFERENCES subjects(id)
    )''')
    
    # 5. Soru Çözüm Denemeleri (Attempts)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS attempts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        quiz_id INTEGER,
        question_id TEXT NOT NULL,
        selected_option TEXT,
        is_correct INTEGER NOT NULL,
        time_spent_seconds INTEGER DEFAULT 0,
        attempted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(quiz_id) REFERENCES quizzes(id),
        FOREIGN KEY(question_id) REFERENCES questions(id)
    )''')
    
    # 6. Yanlış Soru Defteri & Pekiştirme (Wrong Notebook & Spaced Repetition)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS wrong_notebook (
        question_id TEXT PRIMARY KEY,
        wrong_count INTEGER DEFAULT 1,
        correct_streak INTEGER DEFAULT 0,
        last_wrong_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        next_review_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        mastered INTEGER DEFAULT 0,
        notes TEXT,
        FOREIGN KEY(question_id) REFERENCES questions(id)
    )''')
    
    # 7. Sürpriz Sevgi & Motivasyon Notları
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS surprise_notes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        message TEXT NOT NULL,
        is_active INTEGER DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    # 8. Profile-bazlı Yanlış Defteri (Gülse / Misafir ayrımı)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS profile_wrong_notebook (
        profile TEXT NOT NULL DEFAULT 'gulse',
        question_id TEXT NOT NULL,
        wrong_count INTEGER DEFAULT 1,
        correct_streak INTEGER DEFAULT 0,
        last_wrong_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        next_review_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        mastered INTEGER DEFAULT 0,
        notes TEXT,
        PRIMARY KEY (profile, question_id)
    )''')

    # 9. Favori Sorular (Yıldızlı / Tekrar Bakacaklarım)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS favorites (
        profile TEXT NOT NULL DEFAULT 'gulse',
        question_id TEXT NOT NULL,
        note TEXT DEFAULT '',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY (profile, question_id)
    )''')

    # Güvenli şema göçleri (mevcut veriler korunur)
    for alter_sql in [
        "ALTER TABLE quizzes ADD COLUMN profile TEXT DEFAULT 'gulse'",
        "ALTER TABLE quizzes ADD COLUMN blank_count INTEGER DEFAULT 0",
        "ALTER TABLE attempts ADD COLUMN profile TEXT DEFAULT 'gulse'",
        "ALTER TABLE attempts ADD COLUMN is_blank INTEGER DEFAULT 0",
    ]:
        try:
            cursor.execute(alter_sql)
        except Exception:
            pass

    # Eski wrong_notebook kayıtlarını 'gulse' profiline aktar (bir kez / güvenli)
    try:
        cursor.execute('''
        INSERT OR IGNORE INTO profile_wrong_notebook
            (profile, question_id, wrong_count, correct_streak, last_wrong_at, next_review_at, mastered, notes)
        SELECT 'gulse', question_id, wrong_count, correct_streak, last_wrong_at, next_review_at, mastered, notes
        FROM wrong_notebook
        ''')
    except Exception:
        pass

    # Seed Subjects
    cursor.execute("INSERT OR IGNORE INTO subjects (id, name, slug, icon, description) VALUES (1, 'Matematik', 'matematik', '📐', 'YKS TYT Matematik Soru Bankası')")
    cursor.execute("INSERT OR IGNORE INTO subjects (id, name, slug, icon, description) VALUES (2, 'Biyoloji', 'biyoloji', '🧬', 'YKS TYT & AYT Biyoloji Soru Bahçesi')")
    cursor.execute("INSERT OR IGNORE INTO subjects (id, name, slug, icon, description) VALUES (3, 'Kimya', 'kimya', '⚗️', 'YKS TYT Kimya Soru Bankası (Orbital & Aydın)')")
    cursor.execute("INSERT OR IGNORE INTO subjects (id, name, slug, icon, description) VALUES (4, 'Fizik', 'fizik', '⚡', 'YKS TYT Fizik Soru Bankası')")
    cursor.execute("INSERT OR IGNORE INTO subjects (id, name, slug, icon, description) VALUES (5, 'Paragraf (TYT Türkçe)', 'paragraf', '📖', 'TYT Paragraf & Anlam Bilgisi (Kronometre & Paraf IQ)')")
    cursor.execute("INSERT OR IGNORE INTO subjects (id, name, slug, icon, description) VALUES (6, 'Sosyal Bilimler (TYT)', 'sosyal', '🌍', 'TYT Tarih, Coğrafya, Felsefe ve Din Kültürü (Bilgi Sarmal & 3D)')")

    # Seed Default Love Notes
    initial_notes = [
        ("Günün Sürpriz Notu 💌", "Aşkım seni çok seviyorum, bu sınav senin hayallerine giden bir basamak sadece. Birlikte başaracağız! 🌸🫶🏻"),
        ("Biyolog Sevgilinden Not 🧬", "Mitozun evreleri gibi hayatımızın her aşamasında yanındayım. Soruları parçala geç sevgilim! ❤️"),
        ("Matematik Motivasyonu 📐", "Hatalar sadece öğrenmenin kanıtıdır. Her yanlış soru seni dereceye bir adım daha yaklaştırıyor. Gurur duyuyorum seninle! ✨💪"),
        ("Minik Bir Hatırlatma ☕️", "Derin bir nefes al, yorulursan mola ver. Senin sağlığın ve mutluluğun her şeyden önemli bitanem. Seni çok öpüyorum! 🥰")
    ]
    for title, msg in initial_notes:
        cursor.execute("INSERT OR IGNORE INTO surprise_notes (title, message) SELECT ?, ? WHERE NOT EXISTS (SELECT 1 FROM surprise_notes WHERE title = ?)", (title, msg, title))

    conn.commit()
    conn.close()
    sync_json_questions()

def sync_json_questions():
    """data/ klasöründeki JSON soru dosyalarını veritabanıyla senkronize eder.
    Mevcut konu ID'lerini, kullanıcı ilerlemesini ve özel soruları korur;
    sadece eksik soruları toplu (batch) olarak ekler."""
    subject_map = {
        "matematik": 1,
        "biyoloji": 2,
        "kimya": 3,
        "fizik": 4,
        "paragraf": 5,
        "sosyal": 6
    }

    # Önce yerel diskteki JSON dosyalarını belleğe yükle (çok hızlı)
    loaded_items = []
    json_counts = {}
    total_in_json = 0
    for subj_slug, subj_id in subject_map.items():
        subj_dir = os.path.join(DATA_DIR, subj_slug)
        if not os.path.exists(subj_dir):
            continue
        json_counts[subj_id] = 0
        for fname in sorted(os.listdir(subj_dir)):
            if not fname.endswith(".json"):
                continue
            fpath = os.path.join(subj_dir, fname)
            try:
                with open(fpath, "r", encoding="utf-8") as f:
                    q_list = json.load(f)
                if not isinstance(q_list, list):
                    continue
                for item in q_list:
                    q_id = str(item.get("id", ""))
                    if not q_id:
                        continue
                    total_in_json += 1
                    json_counts[subj_id] += 1
                    loaded_items.append((subj_id, q_id, item))
            except Exception as e:
                print(f"[Uyarı] {fname} okunurken hata: {e}")

    conn = get_db()
    cursor = conn.cursor()

    # Tek hafif sorgu ile ders bazında soru sayılarını karşılaştır
    cursor.execute("SELECT subject_id, COUNT(*) as cnt FROM questions GROUP BY subject_id")
    db_counts = {r["subject_id"]: r["cnt"] for r in cursor.fetchall()}

    if all(db_counts.get(sid, 0) >= cnt for sid, cnt in json_counts.items()):
        conn.close()
        print(f"✅ Soru bankası güncel. Toplam: {total_in_json}", flush=True)
        return

    cursor.execute("SELECT id, subject_id, name FROM topics")
    topic_cache = {(r["subject_id"], r["name"]): r["id"] for r in cursor.fetchall()}

    cursor.execute("SELECT id FROM questions")
    existing_q_ids = {r["id"] for r in cursor.fetchall()}

    to_insert = []
    for subj_id, q_id, item in loaded_items:
        if q_id in existing_q_ids:
            continue

        topic_name = item.get("konu") or "Genel"
        topic_id = topic_cache.get((subj_id, topic_name))
        if not topic_id:
            slug = topic_name.lower().replace(" ", "-").replace("ç", "c").replace("ğ", "g").replace("ı", "i").replace("ö", "o").replace("ş", "s").replace("ü", "u")
            cursor.execute("INSERT INTO topics (subject_id, name, slug) VALUES (?, ?, ?)", (subj_id, topic_name, slug))
            topic_id = cursor.lastrowid
            topic_cache[(subj_id, topic_name)] = topic_id

        q_text = item.get("soru", "")
        q_img = item.get("gorsel")
        options = item.get("siklar", [])
        correct = item.get("cevap", "")
        explanation = item.get("aciklama") or item.get("biyologNotu") or ""
        difficulty = item.get("seviye") or "Orta"
        source = item.get("kaynak") or "YKS"

        to_insert.append((q_id, subj_id, topic_id, q_text, q_img, json.dumps(options, ensure_ascii=False), correct, explanation, difficulty, source))
        existing_q_ids.add(q_id)

    if to_insert:
        cursor.executemany('''
        INSERT OR IGNORE INTO questions (id, subject_id, topic_id, question_text, question_image, options_json, correct_option, explanation, difficulty, source)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', to_insert)

    conn.commit()
    conn.close()
    print(f"✅ Soru bankası senkronize edildi. JSON toplam: {total_in_json}, Yeni eklenen: {len(to_insert)}", flush=True)

class AppHandler(BaseHTTPRequestHandler):
    def do_HEAD(self):
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', '0')
        self.end_headers()

    def get_profile(self):
        p = (self.headers.get('X-Profile') or 'gulse').strip().lower()
        return 'misafir' if p == 'misafir' else 'gulse'

    def end_headers(self):
        # CORS & Security headers
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS, PUT, DELETE')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization, X-Profile')
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def json_response(self, data, status=200):
        payload = json.dumps(data, ensure_ascii=False).encode('utf-8')
        accept_enc = self.headers.get('Accept-Encoding', '') if hasattr(self, 'headers') and self.headers else ''
        use_gzip = 'gzip' in accept_enc and len(payload) > 512
        if use_gzip:
            payload = gzip.compress(payload, compresslevel=5)
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        if use_gzip:
            self.send_header('Content-Encoding', 'gzip')
            self.send_header('Vary', 'Accept-Encoding')
        self.send_header('Content-Length', str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def read_json_body(self):
        content_length = int(self.headers.get('Content-Length', 0))
        if content_length == 0:
            return {}
        body = self.rfile.read(content_length)
        return json.loads(body.decode('utf-8'))

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        params = urllib.parse.parse_qs(parsed.query)

        if path == "/health":
            self.json_response({"status": "ok", "db_ready": DB_READY.is_set(), "error": DB_INIT_ERROR})
            return

        # ------------------ API ENDPOINTS ------------------
        if path.startswith("/api/"):
            if not DB_READY.is_set():
                DB_READY.wait(timeout=25)
            try:
                if path == "/api/subjects":
                    self.handle_get_subjects()
                elif path == "/api/topics":
                    self.handle_get_topics(params)
                elif path == "/api/questions":
                    self.handle_get_questions(params)
                elif path == "/api/summaries":
                    self.handle_get_summaries(params)
                elif path == "/api/wrong-notebook":
                    self.handle_get_wrong_notebook(params)
                elif path == "/api/reinforcement":
                    self.handle_get_reinforcement(params)
                elif path == "/api/analytics/overview":
                    self.handle_get_analytics_overview()
                elif path == "/api/notes":
                    self.handle_get_notes()
                elif path == "/api/favorites":
                    self.handle_get_favorites()
                elif path.startswith("/api/quizzes/") and path.endswith("/result"):
                    quiz_id = int(path.split("/")[3])
                    self.handle_get_quiz_result(quiz_id)
                else:
                    self.json_response({"error": "Endpoint bulunamadı"}, status=404)
            except Exception as e:
                traceback.print_exc()
                self.json_response({"success": False, "error": str(e)}, status=500)
        # ------------------ STATIC FILES ------------------
        else:
            self.serve_static(path)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path.startswith("/api/"):
            if not DB_READY.is_set():
                DB_READY.wait(timeout=25)
        try:
            if path == "/api/quizzes/start":
                data = self.read_json_body()
                self.handle_start_quiz(data)
            elif path == "/api/quizzes/answer":
                data = self.read_json_body()
                self.handle_quiz_answer(data)
            elif path == "/api/quizzes/finish":
                data = self.read_json_body()
                self.handle_finish_quiz(data)
            elif path == "/api/notes":
                data = self.read_json_body()
                self.handle_add_note(data)
            elif path == "/api/favorites/toggle":
                data = self.read_json_body()
                self.handle_toggle_favorite(data)
            elif path == "/api/questions/manual":
                data = self.read_json_body()
                self.handle_add_manual_question(data)
            elif path == "/api/upload/pdf-text":
                data = self.read_json_body()
                self.handle_parse_pdf_text(data)
            else:
                self.json_response({"error": "Endpoint bulunamadı"}, status=404)
        except Exception as e:
            traceback.print_exc()
            self.json_response({"success": False, "error": str(e)}, status=500)

    # ------------------ API HANDLERS ------------------

    def handle_get_subjects(self):
        profile = self.get_profile()
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM subjects ORDER BY id ASC")
        subjects = [dict(r) for r in cursor.fetchall()]
        
        for subj in subjects:
            cursor.execute("SELECT COUNT(*) as cnt FROM questions WHERE subject_id = ?", (subj["id"],))
            subj["total_questions"] = cursor.fetchone()["cnt"]
            
            cursor.execute('''
            SELECT 
                COUNT(*) as total_attempts,
                COALESCE(SUM(a.is_correct), 0) as correct_attempts
            FROM attempts a
            JOIN questions q ON a.question_id = q.id
            WHERE q.subject_id = ?
              AND COALESCE(a.profile, 'gulse') = ?
              AND COALESCE(a.is_blank, 0) = 0
            ''', (subj["id"], profile))
            stats = cursor.fetchone()
            tot = stats["total_attempts"] or 0
            cor = stats["correct_attempts"] or 0
            subj["total_attempts"] = tot
            subj["correct_attempts"] = cor
            subj["accuracy_rate"] = round((cor / tot * 100), 1) if tot > 0 else 0
            
            # Yanlış soru sayısı (profile bazlı)
            cursor.execute('''
            SELECT COUNT(*) as cnt FROM profile_wrong_notebook w
            JOIN questions q ON w.question_id = q.id
            WHERE q.subject_id = ? AND w.profile = ? AND w.mastered = 0
            ''', (subj["id"], profile))
            subj["active_wrong_count"] = cursor.fetchone()["cnt"]
            
        conn.close()
        self.json_response({"success": True, "subjects": subjects, "profile": profile})

    def handle_get_topics(self, params):
        profile = self.get_profile()
        conn = get_db()
        cursor = conn.cursor()
        
        subject_id = params.get("subject_id", [None])[0]
        if not subject_id and "subject" in params:
            subj_slug = params["subject"][0]
            cursor.execute("SELECT id FROM subjects WHERE slug = ? OR name LIKE ?", (subj_slug, f"%{subj_slug}%"))
            r = cursor.fetchone()
            if r:
                subject_id = r["id"]

        if subject_id:
            cursor.execute("SELECT * FROM topics WHERE subject_id = ? ORDER BY id ASC", (subject_id,))
        else:
            cursor.execute("SELECT * FROM topics ORDER BY subject_id, id ASC")
            
        topics = [dict(r) for r in cursor.fetchall()]
        filtered_topics = []
        for t in topics:
            cursor.execute("SELECT COUNT(*) as cnt FROM questions WHERE topic_id = ?", (t["id"],))
            cnt = cursor.fetchone()["cnt"]
            t["question_count"] = cnt
            if cnt == 0:
                continue
                
            cursor.execute('''
            SELECT 
                COUNT(CASE WHEN difficulty = 'Kolay' THEN 1 END) as kolay_cnt,
                COUNT(CASE WHEN difficulty = 'Orta' THEN 1 END) as orta_cnt,
                COUNT(CASE WHEN difficulty = 'Zor' THEN 1 END) as zor_cnt,
                COUNT(CASE WHEN difficulty = 'ÖSYM Tarzı' THEN 1 END) as osym_cnt
            FROM questions WHERE topic_id = ?
            ''', (t["id"],))
            diff_counts = cursor.fetchone()
            t["kolay_count"] = diff_counts["kolay_cnt"] or 0
            t["orta_count"] = diff_counts["orta_cnt"] or 0
            t["zor_count"] = diff_counts["zor_cnt"] or 0
            t["osym_count"] = diff_counts["osym_cnt"] or 0
            
            cursor.execute('''
            SELECT 
                COUNT(*) as total,
                COALESCE(SUM(a.is_correct), 0) as correct
            FROM attempts a
            JOIN questions q ON a.question_id = q.id
            WHERE q.topic_id = ?
              AND COALESCE(a.profile, 'gulse') = ?
              AND COALESCE(a.is_blank, 0) = 0
            ''', (t["id"], profile))
            stat = cursor.fetchone()
            tot = stat["total"] or 0
            cor = stat["correct"] or 0
            t["solved_count"] = tot
            t["correct_count"] = cor
            t["accuracy_rate"] = round((cor / tot * 100), 1) if tot > 0 else None
            filtered_topics.append(t)
            
        conn.close()
        self.json_response({"success": True, "topics": filtered_topics})

    def handle_get_questions(self, params):
        profile = self.get_profile()
        conn = get_db()
        cursor = conn.cursor()
        
        query = """
            SELECT q.*, t.name as topic_name, s.name as subject_name
            FROM questions q
            LEFT JOIN topics t ON q.topic_id = t.id
            LEFT JOIN subjects s ON q.subject_id = s.id
            WHERE 1=1
        """
        args = []

        if "id" in params and params["id"][0]:
            query += " AND q.id = ?"
            args.append(str(params["id"][0]))
        
        if "subject" in params:
            subj_val = params["subject"][0]
            if subj_val != "all":
                query += " AND q.subject_id IN (SELECT id FROM subjects WHERE slug = ? OR name LIKE ?)"
                args.extend([subj_val, f"%{subj_val}%"])
                
        if "topic_id" in params and params["topic_id"][0] != "all":
            query += " AND q.topic_id = ?"
            args.append(int(params["topic_id"][0]))
            
        if "difficulty" in params and params["difficulty"][0] != "all":
            query += " AND q.difficulty = ?"
            args.append(params["difficulty"][0])
            
        limit = int(params.get("limit", [50])[0])
        query += " ORDER BY RANDOM() LIMIT ?"
        args.append(limit)
        
        cursor.execute(query, tuple(args))
        rows = cursor.fetchall()

        cursor.execute("SELECT question_id FROM favorites WHERE profile = ?", (profile,))
        fav_ids = {r["question_id"] for r in cursor.fetchall()}
        
        questions = []
        for r in rows:
            item = dict(r)
            item["options"] = json.loads(item["options_json"])
            del item["options_json"]
            item["is_favorite"] = item["id"] in fav_ids
            questions.append(item)
            
        conn.close()
        self.json_response({"success": True, "questions": questions, "count": len(questions)})

    def handle_get_summaries(self, params):
        summaries = []
        for fname in [
            "biyoloji_ozetler.json",
            "matematik_ozetler.json",
            "kimya_ozetler.json",
            "fizik_ozetler.json",
            "paragraf_ozetler.json",
            "sosyal_ozetler.json",
        ]:
            fpath = os.path.join(DATA_DIR, "summaries", fname)
            if os.path.exists(fpath):
                try:
                    with open(fpath, "r", encoding="utf-8") as f:
                        summaries.extend(json.load(f))
                except Exception as e:
                    print(f"[Uyarı] {fname} okunamadı: {e}")
                    
        topic_id = params.get("topic_id", [None])[0]
        subject_id = params.get("subject_id", [None])[0]
        topic_name = params.get("topic_name", [None])[0]
        
        conn = get_db()
        cursor = conn.cursor()

        if topic_id:
            try:
                t_id = int(topic_id)
                cursor.execute("SELECT name FROM topics WHERE id = ?", (t_id,))
                r = cursor.fetchone()
                if r:
                    db_name = r["name"].strip().lower()
                    matched = [s for s in summaries if s.get("topic_name", "").strip().lower() == db_name or db_name in s.get("topic_name", "").strip().lower() or s.get("topic_name", "").strip().lower() in db_name]
                    if matched:
                        conn.close()
                        self.json_response({"success": True, "summary": matched[0]})
                        return
                # Doğrudan topic_id eşleşmesi
                matched_id = [s for s in summaries if s.get("topic_id") == t_id]
                if matched_id:
                    conn.close()
                    self.json_response({"success": True, "summary": matched_id[0]})
                    return
            except Exception:
                pass
                
        if topic_name:
            t_lower = topic_name.strip().lower()
            matched = [s for s in summaries if t_lower in s.get("topic_name", "").lower() or s.get("topic_name", "").lower() in t_lower]
            if matched:
                conn.close()
                self.json_response({"success": True, "summary": matched[0]})
                return

        if subject_id:
            try:
                s_id = int(subject_id)
                cursor.execute("SELECT name FROM topics WHERE subject_id = ? ORDER BY id ASC", (s_id,))
                t_names = [r["name"].strip().lower() for r in cursor.fetchall()]
                matched = [s for s in summaries if any(tn in s.get("topic_name", "").strip().lower() or s.get("topic_name", "").strip().lower() in tn for tn in t_names)]
                conn.close()
                self.json_response({"success": True, "summaries": matched})
                return
            except Exception:
                pass
                
        conn.close()
        self.json_response({"success": True, "summaries": summaries})

    def handle_start_quiz(self, data):
        profile = self.get_profile()
        conn = get_db()
        cursor = conn.cursor()
        
        subject_id = data.get("subject_id")
        topic_id = data.get("topic_id")
        difficulty = data.get("difficulty")
        mode = data.get("mode", "standard") # standard, topic, reinforcement, tyt_mini_deneme, tyt_fen_deneme, tyt_mat_deneme, temel_sinirsiz
        count = int(data.get("count", 10))
        exclude_ids = data.get("exclude_ids") or []

        exam_mode = False
        time_limit_seconds = None
        
        # Soru havuzunu hazırla
        q_pool = []
        if mode == "temel_sinirsiz" or (difficulty and difficulty.lower() == "temel"):
            # Dinamik Temel Matematik Soru Üreteci (Sınırsız & Her Konudan Basit Sorular)
            t_name = None
            resolved_topic_id = topic_id
            if topic_id:
                cursor.execute("SELECT id, name FROM topics WHERE id = ?", (topic_id,))
                row = cursor.fetchone()
                if row:
                    t_name = row["name"]
                    resolved_topic_id = row["id"]
            gen_qs = generate_basic_questions(
                topic_name=t_name,
                count=count,
                topic_id=resolved_topic_id,
                subject_id=subject_id or 1
            )
            for gq in gen_qs:
                # Eğer karma üretildiyse topic_id'yi eşleştirmeye çalış, yoksa ilk matematik konusuna bağla
                tid = gq["topic_id"]
                if not tid:
                    cursor.execute("SELECT id FROM topics WHERE subject_id = 1 AND name = ?", (gq["topic_name"],))
                    trow = cursor.fetchone()
                    if trow:
                        tid = trow["id"]
                    else:
                        cursor.execute("SELECT id FROM topics WHERE subject_id = 1 ORDER BY id ASC LIMIT 1")
                        trow = cursor.fetchone()
                        tid = trow["id"] if trow else 1
                gq["topic_id"] = tid
                cursor.execute('''
                INSERT OR IGNORE INTO questions (id, subject_id, topic_id, question_text, question_image, options_json, correct_option, explanation, difficulty, source)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (gq["id"], gq["subject_id"], tid, gq["question_text"], None, json.dumps(gq["options"], ensure_ascii=False), gq["correct_option"], gq["explanation"], "Temel", gq["source"]))
                q_pool.append({
                    "id": gq["id"],
                    "subject_id": gq["subject_id"],
                    "topic_id": tid,
                    "topic_name": gq["topic_name"],
                    "question_text": gq["question_text"],
                    "question_image": None,
                    "options_json": json.dumps(gq["options"], ensure_ascii=False),
                    "correct_option": gq["correct_option"],
                    "explanation": gq["explanation"],
                    "difficulty": "Temel",
                    "source": gq["source"],
                })
        elif mode == "tyt_mini_deneme":
            exam_mode = True
            time_limit_seconds = 420 # 7 dakika
            # 6 Soruluk TYT Biyoloji Prova Denemesi: 6 üniteden tam 1'er soru
            cursor.execute("SELECT id, name FROM topics WHERE subject_id = 2 ORDER BY id ASC")
            bio_topics = [dict(r) for r in cursor.fetchall()]
            
            # Gerçek TYT formatı: 2 Kolay, 2 Orta, 1 Zor, 1 ÖSYM Tarzı
            diff_patterns = ["Kolay", "Kolay", "Orta", "Orta", "Zor", "ÖSYM Tarzı"]
            random.shuffle(diff_patterns)
            
            for i, topic in enumerate(bio_topics):
                target_diff = diff_patterns[i % len(diff_patterns)]
                cursor.execute("""
                    SELECT q.*, t.name as topic_name, s.name as subject_name
                    FROM questions q 
                    JOIN topics t ON q.topic_id = t.id
                    JOIN subjects s ON q.subject_id = s.id
                    WHERE q.topic_id = ? AND q.difficulty LIKE ? 
                    ORDER BY
                        CASE WHEN q.id NOT IN (SELECT DISTINCT question_id FROM attempts WHERE COALESCE(profile, 'gulse') = ?) THEN 0 ELSE 1 END,
                        RANDOM()
                    LIMIT 1
                """, (topic["id"], f"%{target_diff}%", profile))
                q_row = cursor.fetchone()
                if not q_row:
                    cursor.execute("""
                        SELECT q.*, t.name as topic_name, s.name as subject_name
                        FROM questions q 
                        JOIN topics t ON q.topic_id = t.id
                        JOIN subjects s ON q.subject_id = s.id
                        WHERE q.topic_id = ? 
                        ORDER BY RANDOM() LIMIT 1
                    """, (topic["id"],))
                    q_row = cursor.fetchone()
                if q_row:
                    q_pool.append(dict(q_row))
        elif mode == "tyt_fen_deneme":
            exam_mode = True
            time_limit_seconds = 1200 # 20 dakika
            # Gerçek TYT Fen dağılımı: 7 Fizik (4), 7 Kimya (3), 6 Biyoloji (2) = 20 soru
            fen_plan = [(4, 7), (3, 7), (2, 6)]
            picked_ids = set()
            for s_id, needed in fen_plan:
                cursor.execute("SELECT id FROM topics WHERE subject_id = ? ORDER BY RANDOM()", (s_id,))
                topic_ids = [r["id"] for r in cursor.fetchall()]
                sub_picked = []
                # Önce farklı konulardan 1'er çözülmemiş soru seç
                for tid in topic_ids:
                    if len(sub_picked) >= needed:
                        break
                    cursor.execute("""
                        SELECT q.*, t.name as topic_name, s.name as subject_name
                        FROM questions q
                        JOIN topics t ON q.topic_id = t.id
                        JOIN subjects s ON q.subject_id = s.id
                        WHERE q.topic_id = ? AND q.subject_id = ?
                        ORDER BY
                            CASE WHEN q.id NOT IN (SELECT DISTINCT question_id FROM attempts WHERE COALESCE(profile, 'gulse') = ?) THEN 0 ELSE 1 END,
                            RANDOM()
                        LIMIT 1
                    """, (tid, s_id, profile))
                    row = cursor.fetchone()
                    if row and row["id"] not in picked_ids:
                        sub_picked.append(dict(row))
                        picked_ids.add(row["id"])
                # Eksik kalırsa (ör. Biyoloji 6 ünite = tamam, ama Fizik/Kimya az ise) tamamla
                if len(sub_picked) < needed:
                    rem = needed - len(sub_picked)
                    placeholders = ",".join(["?"] * len(picked_ids)) if picked_ids else "''"
                    sql_fill = f"""
                        SELECT q.*, t.name as topic_name, s.name as subject_name
                        FROM questions q
                        JOIN topics t ON q.topic_id = t.id
                        JOIN subjects s ON q.subject_id = s.id
                        WHERE q.subject_id = ? AND q.id NOT IN ({placeholders})
                        ORDER BY
                            CASE WHEN q.id NOT IN (SELECT DISTINCT question_id FROM attempts WHERE COALESCE(profile, 'gulse') = ?) THEN 0 ELSE 1 END,
                            RANDOM()
                        LIMIT ?
                    """
                    fill_args = (s_id, *picked_ids, profile, rem) if picked_ids else (s_id, profile, rem)
                    cursor.execute(sql_fill, fill_args)
                    for row in cursor.fetchall():
                        sub_picked.append(dict(row))
                        picked_ids.add(row["id"])
                q_pool.extend(sub_picked)
        elif mode == "tyt_mat_deneme":
            exam_mode = True
            time_limit_seconds = 1500 # 25 dakika
            # 20 Soruluk TYT Matematik Mini Deneme (Temel hariç, konulara dengeli dağılım)
            cursor.execute("SELECT id FROM topics WHERE subject_id = 1 ORDER BY RANDOM()")
            math_topic_ids = [r["id"] for r in cursor.fetchall()]
            picked_ids = set()
            for tid in math_topic_ids:
                if len(q_pool) >= 20:
                    break
                cursor.execute("""
                    SELECT q.*, t.name as topic_name, s.name as subject_name
                    FROM questions q
                    JOIN topics t ON q.topic_id = t.id
                    JOIN subjects s ON q.subject_id = s.id
                    WHERE q.topic_id = ? AND q.subject_id = 1 AND q.difficulty != 'Temel'
                    ORDER BY
                        CASE WHEN q.id NOT IN (SELECT DISTINCT question_id FROM attempts WHERE COALESCE(profile, 'gulse') = ?) THEN 0 ELSE 1 END,
                        RANDOM()
                    LIMIT 1
                """, (tid, profile))
                row = cursor.fetchone()
                if row and row["id"] not in picked_ids:
                    q_pool.append(dict(row))
                    picked_ids.add(row["id"])
            if len(q_pool) < 20:
                rem = 20 - len(q_pool)
                placeholders = ",".join(["?"] * len(picked_ids)) if picked_ids else "''"
                sql_fill = f"""
                    SELECT q.*, t.name as topic_name, s.name as subject_name
                    FROM questions q
                    JOIN topics t ON q.topic_id = t.id
                    JOIN subjects s ON q.subject_id = s.id
                    WHERE q.subject_id = 1 AND q.difficulty != 'Temel' AND q.id NOT IN ({placeholders})
                    ORDER BY
                        CASE WHEN q.id NOT IN (SELECT DISTINCT question_id FROM attempts WHERE COALESCE(profile, 'gulse') = ?) THEN 0 ELSE 1 END,
                        RANDOM()
                    LIMIT ?
                """
                fill_args = (*picked_ids, profile, rem) if picked_ids else (profile, rem)
                cursor.execute(sql_fill, fill_args)
                for row in cursor.fetchall():
                    q_pool.append(dict(row))
                    picked_ids.add(row["id"])
        elif mode == "tyt_paragraf_deneme":
            exam_mode = True
            time_limit_seconds = 900 # 15 dakika
            # 15 Soruluk Günlük Paragraf Rutini: 6 konuya dengeli dağılım
            cursor.execute("SELECT id FROM topics WHERE subject_id = 5 ORDER BY id ASC")
            para_topic_ids = [r["id"] for r in cursor.fetchall()]
            picked_ids = set()
            # İlk turda her konudan 2'şer soru (12), kalan 3 soru rastgele konulardan
            for round_idx in range(2):
                for tid in para_topic_ids:
                    if len(q_pool) >= 15:
                        break
                    placeholders = ",".join(["?"] * len(picked_ids)) if picked_ids else "''"
                    sql_p = f"""
                        SELECT q.*, t.name as topic_name, s.name as subject_name
                        FROM questions q
                        JOIN topics t ON q.topic_id = t.id
                        JOIN subjects s ON q.subject_id = s.id
                        WHERE q.topic_id = ? AND q.subject_id = 5 AND q.id NOT IN ({placeholders})
                        ORDER BY
                            CASE WHEN q.id NOT IN (SELECT DISTINCT question_id FROM attempts WHERE COALESCE(profile, 'gulse') = ?) THEN 0 ELSE 1 END,
                            RANDOM()
                        LIMIT 1
                    """
                    args_p = (tid, *picked_ids, profile) if picked_ids else (tid, profile)
                    cursor.execute(sql_p, args_p)
                    row = cursor.fetchone()
                    if row and row["id"] not in picked_ids:
                        q_pool.append(dict(row))
                        picked_ids.add(row["id"])
            if len(q_pool) < 15:
                rem = 15 - len(q_pool)
                placeholders = ",".join(["?"] * len(picked_ids)) if picked_ids else "''"
                sql_fill = f"""
                    SELECT q.*, t.name as topic_name, s.name as subject_name
                    FROM questions q
                    JOIN topics t ON q.topic_id = t.id
                    JOIN subjects s ON q.subject_id = s.id
                    WHERE q.subject_id = 5 AND q.id NOT IN ({placeholders})
                    ORDER BY
                        CASE WHEN q.id NOT IN (SELECT DISTINCT question_id FROM attempts WHERE COALESCE(profile, 'gulse') = ?) THEN 0 ELSE 1 END,
                        RANDOM()
                    LIMIT ?
                """
                fill_args = (*picked_ids, profile, rem) if picked_ids else (profile, rem)
                cursor.execute(sql_fill, fill_args)
                for row in cursor.fetchall():
                    q_pool.append(dict(row))
                    picked_ids.add(row["id"])
        elif mode == "tyt_sosyal_deneme":
            exam_mode = True
            time_limit_seconds = 1200 # 20 dakika
            # Gerçek TYT Sosyal dağılımı: Tarih (5), Coğrafya (5), Felsefe (5), Din (5) = 20 soru
            cursor.execute("SELECT id FROM topics WHERE subject_id = 6 ORDER BY id ASC")
            sos_topic_ids = [r["id"] for r in cursor.fetchall()]
            picked_ids = set()
            for tid in sos_topic_ids:
                cursor.execute("""
                    SELECT q.*, t.name as topic_name, s.name as subject_name
                    FROM questions q
                    JOIN topics t ON q.topic_id = t.id
                    JOIN subjects s ON q.subject_id = s.id
                    WHERE q.topic_id = ? AND q.subject_id = 6
                    ORDER BY
                        CASE WHEN q.id NOT IN (SELECT DISTINCT question_id FROM attempts WHERE COALESCE(profile, 'gulse') = ?) THEN 0 ELSE 1 END,
                        RANDOM()
                    LIMIT 5
                """, (tid, profile))
                for row in cursor.fetchall():
                    if row["id"] not in picked_ids:
                        q_pool.append(dict(row))
                        picked_ids.add(row["id"])
            if len(q_pool) < 20:
                rem = 20 - len(q_pool)
                placeholders = ",".join(["?"] * len(picked_ids)) if picked_ids else "''"
                sql_fill = f"""
                    SELECT q.*, t.name as topic_name, s.name as subject_name
                    FROM questions q
                    JOIN topics t ON q.topic_id = t.id
                    JOIN subjects s ON q.subject_id = s.id
                    WHERE q.subject_id = 6 AND q.id NOT IN ({placeholders})
                    ORDER BY
                        CASE WHEN q.id NOT IN (SELECT DISTINCT question_id FROM attempts WHERE COALESCE(profile, 'gulse') = ?) THEN 0 ELSE 1 END,
                        RANDOM()
                    LIMIT ?
                """
                fill_args = (*picked_ids, profile, rem) if picked_ids else (profile, rem)
                cursor.execute(sql_fill, fill_args)
                for row in cursor.fetchall():
                    q_pool.append(dict(row))
                    picked_ids.add(row["id"])
        elif mode == "reinforcement":
            # Yanlış defterindeki ve zayıf konulardaki soruları önceliklendir (profile bazlı)
            cursor.execute('''
            SELECT q.*, t.name as topic_name, s.name as subject_name
            FROM profile_wrong_notebook w
            JOIN questions q ON w.question_id = q.id
            LEFT JOIN topics t ON q.topic_id = t.id
            LEFT JOIN subjects s ON q.subject_id = s.id
            WHERE w.profile = ? AND (? IS NULL OR q.subject_id = ?) AND w.mastered = 0
            ORDER BY w.wrong_count DESC, w.next_review_at ASC
            LIMIT ?
            ''', (profile, subject_id, subject_id, count))
            q_pool = [dict(r) for r in cursor.fetchall()]
            
            # Eğer yanlış sorusu count'tan azsa, pekiştirme için ilgili konulardan soru ekle
            if len(q_pool) < count:
                needed = count - len(q_pool)
                existing_ids = [q["id"] for q in q_pool]
                placeholders = ",".join(["?"] * len(existing_ids)) if existing_ids else "''"
                cursor.execute(f'''
                SELECT q.*, t.name as topic_name, s.name as subject_name
                FROM questions q
                LEFT JOIN topics t ON q.topic_id = t.id
                LEFT JOIN subjects s ON q.subject_id = s.id
                WHERE (? IS NULL OR q.subject_id = ?) AND q.difficulty != 'Temel' AND q.id NOT IN ({placeholders})
                ORDER BY RANDOM() LIMIT ?
                ''', (subject_id, subject_id, *existing_ids, needed) if existing_ids else (subject_id, subject_id, needed))
                q_pool.extend([dict(r) for r in cursor.fetchall()])
        else:
            query = """
                SELECT q.*, t.name as topic_name, s.name as subject_name
                FROM questions q
                LEFT JOIN topics t ON q.topic_id = t.id
                LEFT JOIN subjects s ON q.subject_id = s.id
                WHERE q.difficulty != 'Temel'
            """
            args = []
            if subject_id:
                query += " AND q.subject_id = ?"
                args.append(subject_id)
            if topic_id:
                query += " AND q.topic_id = ?"
                args.append(topic_id)
            if difficulty and difficulty != "all":
                if difficulty.lower() in ["osym", "ösym", "ösym tarzı", "osym tarzi"]:
                    query += " AND (q.difficulty LIKE '%ÖSYM%' OR q.difficulty LIKE '%osym%')"
                else:
                    query += " AND q.difficulty LIKE ?"
                    args.append(f"%{difficulty}%")
            if exclude_ids:
                placeholders = ",".join(["?"] * len(exclude_ids))
                query += f" AND q.id NOT IN ({placeholders})"
                args.extend(exclude_ids)
            # Önce hiç çözülmemiş soruları getir (çözdükçe yenilenen akış), sonra rastgele
            query += """
                ORDER BY
                    CASE WHEN q.id NOT IN (SELECT DISTINCT question_id FROM attempts WHERE COALESCE(profile, 'gulse') = ?) THEN 0 ELSE 1 END,
                    RANDOM()
                LIMIT ?
            """
            args.append(profile)
            args.append(count)
            cursor.execute(query, tuple(args))
            q_pool = [dict(r) for r in cursor.fetchall()]

            # Eğer exclude_ids yüzünden hiç soru kalmadıysa (konudaki tüm sorular bu oturumda çözüldüyse) exclude olmadan tekrar getir
            if not q_pool and exclude_ids:
                query_reset = """
                    SELECT q.*, t.name as topic_name
                    FROM questions q
                    LEFT JOIN topics t ON q.topic_id = t.id
                    WHERE q.difficulty != 'Temel'
                """
                args_reset = []
                if subject_id:
                    query_reset += " AND q.subject_id = ?"
                    args_reset.append(subject_id)
                if topic_id:
                    query_reset += " AND q.topic_id = ?"
                    args_reset.append(topic_id)
                if difficulty and difficulty != "all":
                    if difficulty.lower() in ["osym", "ösym", "ösym tarzı", "osym tarzi"]:
                        query_reset += " AND (q.difficulty LIKE '%ÖSYM%' OR q.difficulty LIKE '%osym%')"
                    else:
                        query_reset += " AND q.difficulty LIKE ?"
                        args_reset.append(f"%{difficulty}%")
                query_reset += " ORDER BY RANDOM() LIMIT ?"
                args_reset.append(count)
                cursor.execute(query_reset, tuple(args_reset))
                q_pool = [dict(r) for r in cursor.fetchall()]
            
        cursor.execute("SELECT question_id FROM favorites WHERE profile = ?", (profile,))
        fav_ids = {r["question_id"] for r in cursor.fetchall()}

        for q in q_pool:
            q["options"] = json.loads(q["options_json"])
            del q["options_json"]
            q["is_favorite"] = q["id"] in fav_ids
            
        cursor.execute('''
        INSERT INTO quizzes (subject_id, topic_id, mode, total_questions, profile, blank_count)
        VALUES (?, ?, ?, ?, ?, 0)
        ''', (subject_id, topic_id, mode, len(q_pool), profile))
        quiz_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        self.json_response({
            "success": True,
            "quiz_id": quiz_id,
            "mode": mode,
            "exam_mode": exam_mode,
            "time_limit_seconds": time_limit_seconds,
            "total_questions": len(q_pool),
            "questions": q_pool
        })

    def handle_quiz_answer(self, data):
        profile = self.get_profile()
        conn = get_db()
        cursor = conn.cursor()
        
        quiz_id = data.get("quiz_id")
        question_id = str(data.get("question_id"))
        selected_option = str(data.get("selected_option") or "").strip()
        is_blank = bool(data.get("is_blank")) or (selected_option == "")
        time_spent = int(data.get("time_spent", 0))
        
        cursor.execute("SELECT * FROM questions WHERE id = ?", (question_id,))
        q = cursor.fetchone()
        if not q:
            conn.close()
            self.json_response({"error": "Soru bulunamadı"}, status=404)
            return
            
        correct_option = str(q["correct_option"]).strip()
        if is_blank:
            is_correct = 0
        else:
            is_correct = 1 if (selected_option == correct_option) else 0
        
        # Attempt kaydet (profile ve is_blank dahil)
        cursor.execute('''
        INSERT INTO attempts (quiz_id, question_id, selected_option, is_correct, time_spent_seconds, profile, is_blank)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (quiz_id, question_id, "" if is_blank else selected_option, is_correct, time_spent, profile, 1 if is_blank else 0))
        
        # Yanlış defteri & Spaced Repetition Güncellemesi (boş bırakılanlar yanlışa eklenmez!)
        now = datetime.now()
        if not is_blank:
            if not is_correct:
                next_review = now + timedelta(days=1)
                cursor.execute('''
                INSERT INTO profile_wrong_notebook (profile, question_id, wrong_count, correct_streak, last_wrong_at, next_review_at, mastered)
                VALUES (?, ?, 1, 0, ?, ?, 0)
                ON CONFLICT(profile, question_id) DO UPDATE SET
                    wrong_count = wrong_count + 1,
                    correct_streak = 0,
                    last_wrong_at = excluded.last_wrong_at,
                    next_review_at = excluded.next_review_at,
                    mastered = 0
                ''', (profile, question_id, now, next_review))
            else:
                cursor.execute("SELECT * FROM profile_wrong_notebook WHERE profile = ? AND question_id = ?", (profile, question_id))
                wn_entry = cursor.fetchone()
                if wn_entry:
                    streak = wn_entry["correct_streak"] + 1
                    mastered = 1 if streak >= 3 else 0
                    days = 3 if streak == 1 else (7 if streak == 2 else 14)
                    next_review = now + timedelta(days=days)
                    cursor.execute('''
                    UPDATE profile_wrong_notebook SET
                        correct_streak = ?,
                        next_review_at = ?,
                        mastered = ?
                    WHERE profile = ? AND question_id = ?
                    ''', (streak, next_review, mastered, profile, question_id))
                
        # Quiz güncellemesi
        if quiz_id:
            if is_blank:
                cursor.execute("UPDATE quizzes SET blank_count = COALESCE(blank_count, 0) + 1, time_spent_seconds = time_spent_seconds + ? WHERE id = ?", (time_spent, quiz_id))
            elif is_correct:
                cursor.execute("UPDATE quizzes SET correct_count = correct_count + 1, time_spent_seconds = time_spent_seconds + ? WHERE id = ?", (time_spent, quiz_id))
            else:
                cursor.execute("UPDATE quizzes SET wrong_count = wrong_count + 1, time_spent_seconds = time_spent_seconds + ? WHERE id = ?", (time_spent, quiz_id))
                
        conn.commit()
        conn.close()
        
        self.json_response({
            "success": True,
            "is_blank": is_blank,
            "is_correct": bool(is_correct),
            "correct_option": correct_option,
            "explanation": q["explanation"],
            "feedback_title": "Boş Bırakıldı ⏭️" if is_blank else ("Harika! Doğru Yaptın 🎉" if is_correct else "Canın sağ olsun aşkım ❤️"),
            "feedback_msg": q["explanation"] if q["explanation"] else ("Doğru cevap: " + correct_option)
        })

    def handle_finish_quiz(self, data):
        conn = get_db()
        cursor = conn.cursor()
        quiz_id = data.get("quiz_id")
        
        now = datetime.now()
        cursor.execute("UPDATE quizzes SET completed_at = ? WHERE id = ?", (now, quiz_id))
        
        cursor.execute("SELECT * FROM quizzes WHERE id = ?", (quiz_id,))
        quiz_row = cursor.fetchone()
        if not quiz_row:
            conn.close()
            self.json_response({"error": "Quiz bulunamadı"}, status=404)
            return
        quiz = dict(quiz_row)
        
        cursor.execute('''
        SELECT a.*, q.question_text, q.correct_option, q.explanation, q.subject_id,
               t.name as topic_name, s.name as subject_name, s.icon as subject_icon
        FROM attempts a
        JOIN questions q ON a.question_id = q.id
        LEFT JOIN topics t ON q.topic_id = t.id
        LEFT JOIN subjects s ON q.subject_id = s.id
        WHERE a.quiz_id = ?
        ORDER BY a.id ASC
        ''', (quiz_id,))
        attempts = [dict(r) for r in cursor.fetchall()]
        
        conn.commit()
        conn.close()
        
        cor = quiz["correct_count"] or 0
        wrg = quiz["wrong_count"] or 0
        blk = quiz.get("blank_count") or 0
        # Süre dolduysa cevaplanmamış kalan sorular da boş sayılır
        total_q = quiz.get("total_questions") or (cor + wrg + blk)
        unanswered = max(0, total_q - (cor + wrg + blk))
        blk_total = blk + unanswered
        answered = cor + wrg
        rate = round((cor / answered * 100), 1) if answered > 0 else 0
        net_score = round(cor - (wrg * 0.25), 2)
        
        unit_breakdown = []
        subj_map = {}
        for att in attempts:
            is_blk = bool(att.get("is_blank"))
            is_cor = bool(att["is_correct"]) and not is_blk
            s_name = att.get("subject_name") or "Genel"
            s_icon = att.get("subject_icon") or "📚"
            if s_name not in subj_map:
                subj_map[s_name] = {"name": s_name, "icon": s_icon, "correct": 0, "wrong": 0, "blank": 0, "total": 0}
            subj_map[s_name]["total"] += 1
            if is_blk:
                subj_map[s_name]["blank"] += 1
            elif is_cor:
                subj_map[s_name]["correct"] += 1
            else:
                subj_map[s_name]["wrong"] += 1

            unit_breakdown.append({
                "topic_name": att.get("topic_name", ""),
                "subject_name": s_name,
                "subject_id": att.get("subject_id"),
                "question_text": att.get("question_text", ""),
                "is_correct": is_cor,
                "is_blank": is_blk,
                "question_id": att["question_id"],
                "correct_option": att["correct_option"],
                "selected_option": att["selected_option"],
                "explanation": att["explanation"]
            })

        subject_breakdown = list(subj_map.values())
        mode = quiz.get("mode")
        custom_feedback = ""
        if mode == "tyt_mini_deneme":
            if cor == 6:
                custom_feedback = "MÜKEMMELSİN AŞKIM! 6'da 6 TYT Biyoloji Full! 200k değil ilk 50k bile gelir bu azimle! 🏆❤️"
            elif cor >= 4:
                custom_feedback = f"Harika prova bitanem! {net_score:.2f} net yaptın. Yanlış ve boşlara hızlıca bakıp kapatıyoruz! 🌟🌸"
            else:
                custom_feedback = "Hiç moralini bozma aşkım, her deneme bizi 200k hedefine yaklaştıran dev bir adım. Birlikte başaracağız! 🫶🏻❤️"
        elif mode == "tyt_fen_deneme":
            if net_score >= 14:
                custom_feedback = f"EFSANESİN AŞKIM! {net_score:.2f} TYT Fen neti 200k hedefinin ÇOK üstünde! Gurur duyuyorum seninle! 🏆🔥"
            elif net_score >= 9:
                custom_feedback = f"Süper gidiyorsun sevgilim! {net_score:.2f} Fen neti tam 200k bandı! Birkaç küçük tekrarla 15+ nete çıkarız! 🌟"
            else:
                custom_feedback = f"Harika bir deneme deneyimi bitanem ({net_score:.2f} net). Emin olmadıklarını boş bırakmak gerçek sınav refleksidir, adım adım yükseleceğiz! 💪❤️"
        elif mode == "tyt_mat_deneme":
            if net_score >= 14:
                custom_feedback = f"WAOVV! {net_score:.2f} Matematik neti şahane! İlk 12 + Problemler oturmaya başlamış bile! 🏆📐"
            elif net_score >= 8:
                custom_feedback = f"Çok güzel ilerleme aşkım! {net_score:.2f} net yaptın. Yanlışlarını ve boşlarını inceleyelim, her hafta +2 net koyacağız! 🚀❤️"
            else:
                custom_feedback = f"Moral bozmak yok sevgilim ({net_score:.2f} net). Temel Matematik (♾️) moduyla pratik yapıp tekrar denersek farkı göreceksin! 🌱💪"
        elif mode == "tyt_paragraf_deneme":
            if net_score >= 12:
                custom_feedback = f"EFSANE OKUMA HIZI AŞKIM! {net_score:.2f} Paragraf neti ile TYT Türkçeyi domine ediyorsun! 200k değil çok daha yukarısı geliyor! 📖🏆"
            elif net_score >= 8:
                custom_feedback = f"Çok güzel bir rutin bitanem! {net_score:.2f} net yaptın. Yanlış yaptığın soru tiplerinin taktiğine bak, her gün hızlanacaksın! 🌟🌸"
            else:
                custom_feedback = f"Harika başlangıç sevgilim ({net_score:.2f} net). Önce soru kökünü okuma ve eleme taktiğini uygula; her gün 15 paragrafla netin roket gibi artacak! 💪❤️"
        elif mode == "tyt_sosyal_deneme":
            if net_score >= 15:
                custom_feedback = f"MUHTEŞEMSİN AŞKIM! {net_score:.2f} TYT Sosyal neti seni 200k'nın çok üstüne uçurur! 🏆🌍"
            elif net_score >= 10:
                custom_feedback = f"Harika bir Sosyal denemesi bitanem! {net_score:.2f} net cepte! Yanlış yaptığın branşın hap özetine 1 dakika bakıp +5 net daha ekleyelim! 🌟🌸"
            else:
                custom_feedback = f"Çok güzel bir prova sevgilim ({net_score:.2f} net). Sosyalde en hızlı net artan yer burası, düzenli tekrarla 14+ nete uçacağız! 💪❤️"
        
        self.json_response({
            "success": True,
            "quiz": quiz,
            "blank_count": blk_total,
            "accuracy_rate": rate,
            "net_score": net_score,
            "subject_breakdown": subject_breakdown,
            "unit_breakdown": unit_breakdown,
            "custom_feedback": custom_feedback,
            "attempts": attempts
        })

    def handle_get_quiz_result(self, quiz_id):
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM quizzes WHERE id = ?", (quiz_id,))
        row = cursor.fetchone()
        if not row:
            conn.close()
            self.json_response({"error": "Quiz bulunamadı"}, status=404)
            return
            
        quiz = dict(row)
        cursor.execute('''
        SELECT a.*, q.question_text, q.correct_option, q.explanation, t.name as topic_name
        FROM attempts a
        JOIN questions q ON a.question_id = q.id
        LEFT JOIN topics t ON q.topic_id = t.id
        WHERE a.quiz_id = ?
        ORDER BY a.id ASC
        ''', (quiz_id,))
        attempts = [dict(r) for r in cursor.fetchall()]
        conn.close()
        
        tot = quiz["correct_count"] + quiz["wrong_count"]
        rate = round((quiz["correct_count"] / tot * 100), 1) if tot > 0 else 0
        self.json_response({"success": True, "quiz": quiz, "accuracy_rate": rate, "attempts": attempts})

    def handle_get_wrong_notebook(self, params):
        profile = self.get_profile()
        conn = get_db()
        cursor = conn.cursor()
        
        subject_id = params.get("subject_id", [None])[0]
        
        query = '''
        SELECT 
            w.*,
            q.question_text,
            q.question_image,
            q.options_json,
            q.correct_option,
            q.explanation,
            q.difficulty,
            s.name as subject_name,
            s.icon as subject_icon,
            t.name as topic_name
        FROM profile_wrong_notebook w
        JOIN questions q ON w.question_id = q.id
        JOIN subjects s ON q.subject_id = s.id
        JOIN topics t ON q.topic_id = t.id
        WHERE w.profile = ? AND w.mastered = 0
        '''
        args = [profile]
        if subject_id:
            query += " AND q.subject_id = ?"
            args.append(subject_id)
            
        query += " ORDER BY w.wrong_count DESC, w.last_wrong_at DESC"
        cursor.execute(query, tuple(args))
        rows = cursor.fetchall()
        
        wrongs = []
        for r in rows:
            item = dict(r)
            item["options"] = json.loads(item["options_json"])
            del item["options_json"]
            wrongs.append(item)
            
        conn.close()
        self.json_response({"success": True, "wrong_questions": wrongs, "count": len(wrongs)})

    def handle_get_favorites(self):
        profile = self.get_profile()
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
        SELECT 
            f.question_id, f.note, f.created_at as favorited_at,
            q.subject_id, q.topic_id, q.question_text, q.question_image,
            q.options_json, q.correct_option, q.explanation, q.difficulty, q.source,
            s.name as subject_name, s.icon as subject_icon,
            t.name as topic_name
        FROM favorites f
        JOIN questions q ON f.question_id = q.id
        JOIN subjects s ON q.subject_id = s.id
        JOIN topics t ON q.topic_id = t.id
        WHERE f.profile = ?
        ORDER BY f.created_at DESC
        ''', (profile,))
        rows = cursor.fetchall()
        favs = []
        for r in rows:
            item = dict(r)
            item["options"] = json.loads(item["options_json"])
            del item["options_json"]
            favs.append(item)
        conn.close()
        self.json_response({"success": True, "favorites": favs, "count": len(favs)})

    def handle_toggle_favorite(self, data):
        profile = self.get_profile()
        question_id = str(data.get("question_id") or "").strip()
        note = str(data.get("note") or "").strip()
        if not question_id:
            self.json_response({"success": False, "error": "question_id gerekli"}, status=400)
            return
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT 1 FROM favorites WHERE profile = ? AND question_id = ?", (profile, question_id))
        exists = cursor.fetchone()
        if exists:
            cursor.execute("DELETE FROM favorites WHERE profile = ? AND question_id = ?", (profile, question_id))
            is_fav = False
        else:
            cursor.execute("INSERT INTO favorites (profile, question_id, note) VALUES (?, ?, ?)", (profile, question_id, note))
            is_fav = True
        cursor.execute("SELECT question_id FROM favorites WHERE profile = ?", (profile,))
        fav_ids = [r["question_id"] for r in cursor.fetchall()]
        conn.commit()
        conn.close()
        self.json_response({"success": True, "is_favorite": is_fav, "favorite_ids": fav_ids})

    def handle_get_reinforcement(self, params):
        """Pekiştirme oturumu için hedeflenmiş akıllı soru seçimi."""
        profile = self.get_profile()
        conn = get_db()
        cursor = conn.cursor()
        
        limit = int(params.get("limit", [10])[0])
        subject_id = params.get("subject_id", [None])[0]
        
        # 1. En çok yanlış yapılan sorular (profile bazlı)
        query1 = '''
        SELECT q.*, w.wrong_count, t.name as topic_name, s.name as subject_name
        FROM profile_wrong_notebook w
        JOIN questions q ON w.question_id = q.id
        JOIN topics t ON q.topic_id = t.id
        JOIN subjects s ON q.subject_id = s.id
        WHERE w.profile = ? AND w.mastered = 0 AND (? IS NULL OR q.subject_id = ?)
        ORDER BY w.wrong_count DESC, w.next_review_at ASC
        LIMIT ?
        '''
        cursor.execute(query1, (profile, subject_id, subject_id, limit))
        wrongs = [dict(r) for r in cursor.fetchall()]
        
        for q in wrongs:
            q["options"] = json.loads(q["options_json"])
            del q["options_json"]
            q["reason"] = f"Yanlış Defteri ({q['wrong_count']} kez hata yapıldı)"
            
        conn.close()
        self.json_response({"success": True, "questions": wrongs, "count": len(wrongs)})

    def handle_get_analytics_overview(self):
        profile = self.get_profile()
        conn = get_db()
        cursor = conn.cursor()
        
        # 1. Toplam İstatistikler (boş bırakılanlar doğruluk oranını bozmasın)
        cursor.execute('''
        SELECT 
            COUNT(*) as total_attempts,
            COALESCE(SUM(is_correct), 0) as correct_attempts,
            COALESCE(SUM(time_spent_seconds), 0) as total_time
        FROM attempts
        WHERE COALESCE(profile, 'gulse') = ?
          AND COALESCE(is_blank, 0) = 0
        ''', (profile,))
        stat = cursor.fetchone()
        tot = stat["total_attempts"] or 0
        cor = stat["correct_attempts"] or 0
        rate = round((cor / tot * 100), 1) if tot > 0 else 0
        
        # 2. Günlük Seri (Streak)
        cursor.execute('''
        SELECT DISTINCT DATE(attempted_at) as d 
        FROM attempts 
        WHERE COALESCE(profile, 'gulse') = ?
        ORDER BY d DESC
        ''', (profile,))
        dates = [r["d"] for r in cursor.fetchall()]
        
        streak = 0
        today_str = date.today().isoformat()
        yesterday_str = (date.today() - timedelta(days=1)).isoformat()
        
        if dates:
            if dates[0] == today_str:
                streak = 1
                curr = date.today() - timedelta(days=1)
                for d in dates[1:]:
                    if d == curr.isoformat():
                        streak += 1
                        curr -= timedelta(days=1)
                    else:
                        break
            elif dates[0] == yesterday_str:
                streak = 1
                curr = date.today() - timedelta(days=2)
                for d in dates[1:]:
                    if d == curr.isoformat():
                        streak += 1
                        curr -= timedelta(days=1)
                    else:
                        break
                        
        if streak == 0 and len(dates) > 0:
            streak = 1
            
        # 3. Son 7 Günlük Aktivite
        weekly_data = []
        days_tr = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"]
        for i in range(6, -1, -1):
            d = date.today() - timedelta(days=i)
            d_str = d.isoformat()
            cursor.execute('''
            SELECT 
                COUNT(*) as count,
                COALESCE(SUM(is_correct), 0) as correct
            FROM attempts 
            WHERE DATE(attempted_at) = ?
              AND COALESCE(profile, 'gulse') = ?
              AND COALESCE(is_blank, 0) = 0
            ''', (d_str, profile))
            r = cursor.fetchone()
            cnt = r["count"] or 0
            c = r["correct"] or 0
            weekly_data.append({
                "date": d_str,
                "day_name": days_tr[d.weekday()],
                "count": cnt,
                "correct": c,
                "wrong": cnt - c
            })
            
        # 4. Ders Bazlı Kıyaslama
        cursor.execute('''
        SELECT 
            s.id, s.name, s.icon,
            COUNT(a.id) as total,
            COALESCE(SUM(a.is_correct), 0) as correct
        FROM subjects s
        LEFT JOIN questions q ON q.subject_id = s.id
        LEFT JOIN attempts a ON a.question_id = q.id
            AND COALESCE(a.profile, 'gulse') = ?
            AND COALESCE(a.is_blank, 0) = 0
        GROUP BY s.id
        ''', (profile,))
        subj_stats = []
        for r in cursor.fetchall():
            s_tot = r["total"] or 0
            s_cor = r["correct"] or 0
            subj_stats.append({
                "id": r["id"],
                "name": r["name"],
                "icon": r["icon"],
                "total": s_tot,
                "correct": s_cor,
                "wrong": s_tot - s_cor,
                "rate": round((s_cor / s_tot * 100), 1) if s_tot > 0 else 0
            })
            
        # 5. En Zayıf ve En Güçlü Konular
        cursor.execute('''
        SELECT 
            t.id as topic_id,
            s.id as subject_id,
            t.name as topic_name,
            s.name as subject_name,
            COUNT(a.id) as total,
            COALESCE(SUM(a.is_correct), 0) as correct
        FROM topics t
        JOIN subjects s ON t.subject_id = s.id
        JOIN questions q ON q.topic_id = t.id
        JOIN attempts a ON a.question_id = q.id
            AND COALESCE(a.profile, 'gulse') = ?
            AND COALESCE(a.is_blank, 0) = 0
        GROUP BY t.id
        HAVING COUNT(a.id) >= 2
        ORDER BY (CAST(SUM(a.is_correct) AS FLOAT) / COUNT(a.id)) ASC
        ''', (profile,))
        weak_topics = []
        for r in cursor.fetchall():
            t_tot = r["total"]
            t_cor = r["correct"]
            weak_topics.append({
                "topic_id": r["topic_id"],
                "subject_id": r["subject_id"],
                "topic": r["topic_name"],
                "subject": r["subject_name"],
                "total": t_tot,
                "correct": t_cor,
                "rate": round((t_cor / t_tot * 100), 1)
            })
            
        # 6. Daily Quest & 200k Target + YKS Countdown
        today_str = date.today().isoformat()
        cursor.execute('''
            SELECT COUNT(*) as cnt FROM attempts
            WHERE DATE(attempted_at) = ? AND COALESCE(profile, 'gulse') = ? AND COALESCE(is_blank, 0) = 0
        ''', (today_str, profile))
        today_solved = cursor.fetchone()["cnt"] or 0

        cursor.execute('''
            SELECT COUNT(*) as cnt FROM quizzes
            WHERE mode IN ('tyt_mini_deneme', 'tyt_fen_deneme', 'tyt_mat_deneme', 'tyt_paragraf_deneme', 'tyt_sosyal_deneme')
              AND DATE(started_at) = ?
              AND COALESCE(profile, 'gulse') = ?
        ''', (today_str, profile))
        today_mini_deneme = cursor.fetchone()["cnt"] or 0

        cursor.execute('''
            SELECT COUNT(*) as cnt FROM attempts a
            JOIN profile_wrong_notebook w ON a.question_id = w.question_id AND w.profile = ?
            WHERE DATE(a.attempted_at) = ? AND COALESCE(a.profile, 'gulse') = ? AND COALESCE(a.is_blank, 0) = 0
        ''', (profile, today_str, profile))
        today_reinforce = cursor.fetchone()["cnt"] or 0

        cursor.execute("SELECT COUNT(*) as cnt FROM favorites WHERE profile = ?", (profile,))
        fav_count = cursor.fetchone()["cnt"] or 0

        daily_quest = {
            "today_solved": today_solved,
            "goal_solved": 20,
            "solved_completed": today_solved >= 20,
            "today_mini_deneme": today_mini_deneme,
            "goal_mini_deneme": 1,
            "mini_deneme_completed": today_mini_deneme >= 1,
            "today_reinforce": today_reinforce,
            "goal_reinforce": 5,
            "reinforce_completed": today_reinforce >= 5
        }

        goal_questions = 2000
        progress_pct = min(round((tot / goal_questions) * 100, 1), 100) if goal_questions > 0 else 0
        rank_stage = "Temel Seviye 🚀"
        if tot >= 1500:
            rank_stage = "Dereceye Koşan Prenses 👑 (200k Hedefi Çok Yakın!)"
        elif tot >= 900:
            rank_stage = "200k Adayı 🔥 (Harika İlerleme)"
        elif tot >= 400:
            rank_stage = "Yolcu & Azimli 🌟 (Hızlanıyoruz)"
        elif tot >= 100:
            rank_stage = "Temel Atıldı 💪"

        # YKS Geri Sayım (Dinamik)
        today_d = date.today()
        if today_d > date(2026, 6, 21):
            yks_date = date(2027, 6, 19)
            yks_label = "YKS 2027"
        else:
            yks_date = date(2026, 6, 20)
            yks_label = "YKS 2026"
        days_left = max((yks_date - today_d).days, 0)
        yks_countdown = {
            "target_date": yks_date.isoformat(),
            "days_left": days_left,
            "label": yks_label
        }

        target_200k = {
            "current_solved": tot,
            "goal_questions": goal_questions,
            "progress_pct": progress_pct,
            "rank_stage": rank_stage,
            "target_rank": "200.000",
            "yks_countdown": yks_countdown
        }
            
        conn.close()
        
        self.json_response({
            "success": True,
            "profile": profile,
            "favorites_count": fav_count,
            "overall": {
                "total_solved": tot,
                "total_correct": cor,
                "total_wrong": tot - cor,
                "accuracy_rate": rate,
                "streak_days": streak,
                "total_time_seconds": stat["total_time"]
            },
            "weekly": weekly_data,
            "subjects": subj_stats,
            "weak_topics": weak_topics[:5],
            "strong_topics": sorted(weak_topics, key=lambda x: x["rate"], reverse=True)[:5] if weak_topics else [],
            "daily_quest": daily_quest,
            "target_200k": target_200k
        })

    def handle_get_notes(self):
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM surprise_notes WHERE is_active = 1 ORDER BY RANDOM()")
        notes = [dict(r) for r in cursor.fetchall()]
        conn.close()
        self.json_response({"success": True, "notes": notes})

    def handle_add_note(self, data):
        conn = get_db()
        cursor = conn.cursor()
        title = data.get("title", "Sana Özel Not 💌")
        msg = data.get("message", "")
        if not msg:
            conn.close()
            self.json_response({"error": "Mesaj boş olamaz"}, status=400)
            return
        cursor.execute("INSERT INTO surprise_notes (title, message) VALUES (?, ?)", (title, msg))
        conn.commit()
        conn.close()
        self.json_response({"success": True, "message": "Not eklendi"})

    def handle_add_manual_question(self, data):
        conn = get_db()
        cursor = conn.cursor()
        
        q_id = data.get("id") or f"custom_{int(datetime.now().timestamp())}"
        subj_id = int(data.get("subject_id", 1))
        topic_name = data.get("topic_name", "Genel")
        
        # Topic bul veya ekle
        cursor.execute("SELECT id FROM topics WHERE subject_id = ? AND name = ?", (subj_id, topic_name))
        r = cursor.fetchone()
        if r:
            topic_id = r["id"]
        else:
            slug = topic_name.lower().replace(" ", "-")
            cursor.execute("INSERT INTO topics (subject_id, name, slug) VALUES (?, ?, ?)", (subj_id, topic_name, slug))
            topic_id = cursor.lastrowid
            
        q_text = data.get("question_text", "")
        q_img = data.get("question_image")
        options = data.get("options", ["A", "B", "C", "D", "E"])
        correct = data.get("correct_option", "")
        explanation = data.get("explanation", "")
        difficulty = data.get("difficulty", "Orta")
        source = data.get("source", "PDF / Manuel")
        
        cursor.execute('''
        INSERT OR REPLACE INTO questions (id, subject_id, topic_id, question_text, question_image, options_json, correct_option, explanation, difficulty, source)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (q_id, subj_id, topic_id, q_text, q_img, json.dumps(options, ensure_ascii=False), correct, explanation, difficulty, source))
        conn.commit()
        conn.close()
        self.json_response({"success": True, "question_id": q_id})

    def handle_parse_pdf_text(self, data):
        """PDF metnini otomatik olarak soru, şık ve cevaplara bölen akıllı ayrıştırıcı."""
        raw_text = data.get("text", "")
        subject_id = int(data.get("subject_id", 1))
        topic_name = data.get("topic_name", "PDF Soru Bankası")
        
        import re
        # Soru kalıplarını bul (Örn: Soru 1, 1., 1), vs)
        pattern = re.compile(r'(?:Soru\s*\d+|\b\d+\s*[\.\)])\s*(.*?)(?=(?:Soru\s*\d+|\b\d+\s*[\.\)])|\Z)', re.DOTALL | re.IGNORECASE)
        matches = pattern.findall(raw_text)
        
        extracted_questions = []
        q_index = 1
        for block in matches:
            block = block.strip()
            if len(block) < 20:
                continue
                
            # Şıkları ayrıştır (A), B), C), D), E) veya A., B., C., D., E.)
            opt_pattern = re.compile(r'([A-E])[\.\)]\s*(.*?)(?=[A-E][\.\)]|\Z)', re.DOTALL)
            opt_matches = opt_pattern.findall(block)
            
            if len(opt_matches) >= 4:
                # Soru metni ilk şıktan önceki kısımdır
                first_opt_match = re.search(r'[A-E][\.\)]', block)
                q_text = block[:first_opt_match.start()].strip() if first_opt_match else block
                options = [m[1].strip() for m in opt_matches]
                
                # Cevap arama (Cevap: A veya Doğru: B gibi)
                ans_match = re.search(r'(?:Cevap|Yanıt|Doğru\s*Cevap)\s*[:\-]?\s*([A-E])', block, re.IGNORECASE)
                correct_letter = ans_match.group(1).upper() if ans_match else "A"
                letter_idx = ord(correct_letter) - ord('A')
                correct_option = options[letter_idx] if 0 <= letter_idx < len(options) else (options[0] if options else "")
                
                extracted_questions.append({
                    "id": f"pdf_import_{int(datetime.now().timestamp())}_{q_index}",
                    "subject_id": subject_id,
                    "topic_name": topic_name,
                    "question_text": q_text,
                    "options": options,
                    "correct_option": correct_option,
                    "difficulty": "Orta",
                    "explanation": "PDF soru bankasından otomatik aktarılmıştır."
                })
                q_index += 1
                
        self.json_response({
            "success": True,
            "parsed_count": len(extracted_questions),
            "questions": extracted_questions
        })

    # ------------------ STATIC FILE SERVER ------------------

    def serve_static(self, path):
        if path == "/" or path == "":
            path = "/index.html"
            
        clean_path = path.lstrip("/")
        # Güvenlik: Dizin dışına çıkışı engelle
        full_path = os.path.normpath(os.path.join(FRONTEND_DIR, clean_path))
        if not full_path.startswith(FRONTEND_DIR):
            self.send_error(403, "Erişim engellendi")
            return
            
        if not os.path.exists(full_path) or os.path.isdir(full_path):
            # Dosya bulunamazsa index.html'e fallback (SPA)
            full_path = os.path.join(FRONTEND_DIR, "index.html")
            
        mime_type, _ = mimetypes.guess_type(full_path)
        if not mime_type:
            mime_type = "application/octet-stream"
            
        try:
            with open(full_path, "rb") as f:
                content = f.read()

            is_text = any(t in mime_type for t in ("text", "javascript", "json", "svg"))
            accept_enc = self.headers.get('Accept-Encoding', '') if hasattr(self, 'headers') and self.headers else ''
            use_gzip = is_text and 'gzip' in accept_enc and len(content) > 512
            if use_gzip:
                content = gzip.compress(content, compresslevel=5)

            # Akıllı mobil önbellekleme: soru görselleri 7 gün saklanır, uygulama dosyaları güncel kalır
            if clean_path.startswith("img/") and not clean_path.endswith(".svg"):
                cache_hdr = "public, max-age=604800, immutable"
            elif clean_path == "sw.js":
                cache_hdr = "no-cache, must-revalidate"
            else:
                cache_hdr = "no-cache"

            self.send_response(200)
            self.send_header('Content-Type', f"{mime_type}; charset=utf-8" if ("text" in mime_type or "javascript" in mime_type or "json" in mime_type) else mime_type)
            if use_gzip:
                self.send_header('Content-Encoding', 'gzip')
                self.send_header('Vary', 'Accept-Encoding')
            self.send_header('Content-Length', str(len(content)))
            self.send_header('Cache-Control', cache_hdr)
            self.end_headers()
            self.wfile.write(content)
        except Exception as e:
            self.send_error(500, f"Dosya okunurken hata: {e}")

def _bg_init():
    global DB_INIT_ERROR
    try:
        init_db()
    except Exception as e:
        DB_INIT_ERROR = str(e)
        traceback.print_exc()
    finally:
        DB_READY.set()

def run_server(port=8000):
    print("=" * 60, flush=True)
    print("🌸 Gülse'nin YKS Soru Bahçesi Sunucusu Başlatılıyor...", flush=True)
    print(f"📁 Proje Dizini: {BASE_DIR}", flush=True)

    server_address = ('0.0.0.0', port)
    ThreadingHTTPServer.allow_reuse_address = True
    httpd = ThreadingHTTPServer(server_address, AppHandler)
    print(f"🚀 Sunucu portu açıldı: http://localhost:{port}", flush=True)
    print("⚙️ Veritabanı arka planda hazırlanıyor...", flush=True)
    threading.Thread(target=_bg_init, daemon=True).start()
    print("=" * 60, flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nSunucu kapatıldı.", flush=True)
        httpd.server_close()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            pass
    run_server(port)
