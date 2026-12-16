import sqlite3
import hashlib
import json
from datetime import datetime

DB_NAME = "examcraft_saas.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS test_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            subject TEXT,
            topic TEXT,
            total_q INTEGER,
            attempted INTEGER,
            correct INTEGER,
            wrong INTEGER,
            percentage REAL,
            weak_areas TEXT,
            created_at TEXT
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS past_papers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            board TEXT,
            year TEXT,
            class_level TEXT,
            subject TEXT,
            mcqs_json TEXT,
            uploaded_by TEXT,
            created_at TEXT
        )
    """)
    conn.commit()
    conn.close()

def hash_pwd(password):
    return hashlib.sha256(password.encode()).hexdigest()

def register_user(username, email, password):
    try:
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        c.execute(
            "INSERT INTO users (username, email, password_hash, created_at) VALUES (?, ?, ?, ?)",
            (username.strip(), email.strip(), hash_pwd(password), datetime.now().strftime("%Y-%m-%d %H:%M"))
        )
        conn.commit()
        conn.close()
        return True, "Account created successfully! Please log in."
    except sqlite3.IntegrityError:
        return False, "Username or email already exists."

def login_user(username, password):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT username, email FROM users WHERE username = ? AND password_hash = ?", (username.strip(), hash_pwd(password)))
    row = c.fetchone()
    conn.close()
    if row:
        return True, {"username": row[0], "email": row[1]}
    return False, "Invalid username or password."

def save_test_result(username, subject, topic, total_q, attempted, correct, wrong, percentage, weak_areas):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""
        INSERT INTO test_history (username, subject, topic, total_q, attempted, correct, wrong, percentage, weak_areas, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        username or "Guest",
        subject,
        topic,
        total_q,
        attempted,
        correct,
        wrong,
        round(percentage, 2),
        ", ".join(weak_areas) if weak_areas else "None",
        datetime.now().strftime("%Y-%m-%d %H:%M")
    ))
    conn.commit()
    conn.close()

def get_user_history(username):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT subject, topic, total_q, correct, wrong, percentage, weak_areas, created_at FROM test_history WHERE username = ? ORDER BY id DESC", (username,))
    rows = c.fetchall()
    conn.close()
    return rows

def save_to_library(title, board, year, class_level, subject, mcqs, uploaded_by="Admin"):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""
        INSERT INTO past_papers (title, board, year, class_level, subject, mcqs_json, uploaded_by, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (title, board, year, class_level, subject, json.dumps(mcqs), uploaded_by, datetime.now().strftime("%Y-%m-%d")))
    conn.commit()
    conn.close()

def search_library(board="All", year="All", subject_query=""):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    query = "SELECT id, title, board, year, class_level, subject, mcqs_json, uploaded_by FROM past_papers WHERE 1=1"
    params = []
    if board != "All":
        query += " AND board = ?"
        params.append(board)
    if year != "All":
        query += " AND year = ?"
        params.append(year)
    if subject_query.strip():
        query += " AND (subject LIKE ? OR title LIKE ?)"
        params.extend([f"%{subject_query.strip()}%", f"%{subject_query.strip()}%"])
    query += " ORDER BY id DESC"
    c.execute(query, params)
    rows = c.fetchall()
    conn.close()
    return rows
