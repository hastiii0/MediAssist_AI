"""SQLite database connection, schema initialization, and safe migrations."""

from contextlib import contextmanager
from pathlib import Path
import sqlite3
from typing import Iterator

# Always store the SQLite file inside the database/ folder
DB_PATH = Path(__file__).resolve().parent / "mediassist.db"

DEFAULT_HEALTH_TIPS = [
    # 1. Nutrition
    (
        "Nutrition",
        "Build a Balanced Plate",
        "Aim to fill half your plate with colorful vegetables and fruits, one quarter with whole grains, and one quarter with lean protein for steady daily nutrition.",
    ),
    (
        "Nutrition",
        "Include Fiber-Rich Whole Foods",
        "Whole grains, beans, lentils, vegetables, and fruits provide dietary fiber that supports healthy digestion and helps keep energy levels steady between meals.",
    ),
    # 2. Hydration
    (
        "Hydration",
        "Stay Consistently Hydrated",
        "Drink water steadily throughout the day rather than all at once. Plain water helps regulate body temperature, support digestion, and maintain daily energy.",
    ),
    (
        "Hydration",
        "Limit Sugary Beverages",
        "Choosing plain water, sparkling water, or unsweetened herbal tea instead of sugary sodas and energy drinks helps maintain hydration without excess added sugar.",
    ),
    # 3. Sleep
    (
        "Sleep",
        "Keep a Regular Sleep Schedule",
        "Going to bed and waking up at the same time each day—even on weekends—helps support your body's natural circadian rhythm and daytime focus.",
    ),
    (
        "Sleep",
        "Create a Screen-Free Wind-Down",
        "Dimming bright lights and stepping away from phones or laptops 30–60 minutes before bedtime can make it easier for your mind and body to settle into rest.",
    ),
    # 4. Exercise
    (
        "Exercise",
        "Move Every Hour",
        "If you sit for long study or work sessions, stand up and stretch or walk for 3–5 minutes every hour to reduce stiffness and support circulation.",
    ),
    (
        "Exercise",
        "Aim for Regular Moderate Movement",
        "Consistent activities such as brisk walking, cycling, swimming, or light strength exercises most days of the week support cardiovascular fitness, mood, and joint mobility.",
    ),
    # 5. Mental Wellness
    (
        "Mental Wellness",
        "Practice 4-4-4 Box Breathing",
        "When feeling stressed, inhale slowly for 4 seconds, hold for 4 seconds, exhale for 4 seconds, and pause for 4 seconds to help calm your nervous system.",
    ),
    (
        "Mental Wellness",
        "Take Short Mindful Breaks",
        "Stepping outside for fresh air, journaling brief thoughts, or checking in with a friend or family member can help relieve mental fatigue during busy weeks.",
    ),
    # 6. Personal Hygiene
    (
        "Personal Hygiene",
        "Wash Hands Thoroughly with Soap",
        "Washing your hands with soap and clean water for at least 20 seconds before meals, after using the restroom, and after returning home helps reduce everyday infections.",
    ),
    (
        "Personal Hygiene",
        "Maintain Daily Oral & Sleep Hygiene",
        "Brushing twice daily with fluoride toothpaste, flossing regularly, and keeping bedding clean are simple habits that support long-term oral and skin health.",
    ),
    # 7. Preventive Healthcare
    (
        "Preventive Healthcare",
        "Track Questions Before Doctor Visits",
        "Keep a simple note of your symptoms, current medicines, and lab report questions ahead of appointments so you can have clearer discussions with your doctor.",
    ),
    (
        "Preventive Healthcare",
        "Keep Routine Checkups & Screenings Updated",
        "Routine preventive checkups, blood pressure monitoring, and age-appropriate screenings discussed with a clinician help identify health changes early.",
    ),
]


@contextmanager
def get_connection(db_path: Path | str | None = None) -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection with dictionary-style rows and close it cleanly."""
    target_path = Path(db_path) if db_path else DB_PATH
    target_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(target_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
    finally:
        conn.close()


def _ensure_column(
    conn: sqlite3.Connection,
    table_name: str,
    column_name: str,
    column_definition: str,
) -> None:
    """Safely add a missing column to an existing table without losing data."""
    columns = {
        row["name"]
        for row in conn.execute(f"PRAGMA table_info({table_name})").fetchall()
    }
    if column_name not in columns:
        conn.execute(
            f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_definition};"
        )


def init_db(db_path: Path | str | None = None) -> None:
    """Create required database tables, apply safe migrations, and seed tips."""
    with get_connection(db_path) as conn:
        # 1. Users table (Phase 2 + Phase 3 profile fields)
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'admin')),
                is_active INTEGER NOT NULL DEFAULT 1,
                phone TEXT NOT NULL DEFAULT '',
                age INTEGER,
                gender TEXT NOT NULL DEFAULT '',
                blood_group TEXT NOT NULL DEFAULT '',
                emergency_contact TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );
            """
        )

        # Safe migration for existing Phase 2 databases
        _ensure_column(conn, "users", "phone", "TEXT NOT NULL DEFAULT ''")
        _ensure_column(conn, "users", "age", "INTEGER")
        _ensure_column(conn, "users", "gender", "TEXT NOT NULL DEFAULT ''")
        _ensure_column(conn, "users", "blood_group", "TEXT NOT NULL DEFAULT ''")
        _ensure_column(conn, "users", "emergency_contact", "TEXT NOT NULL DEFAULT ''")

        # 2. Reports table (for Report History and Phase 5 PDF analysis)
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                file_name TEXT NOT NULL,
                report_type TEXT NOT NULL DEFAULT 'pdf_analysis',
                extracted_text TEXT NOT NULL DEFAULT '',
                ai_output TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            );
            """
        )

        # 3. Chat history table (for Dashboard stats & upcoming Phase 5 Chatbot)
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS chat_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
                message TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            );
            """
        )

        # 4. Health tips table (educational wellness content)
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS health_tips (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );
            """
        )

        # 5. User activity table (privacy-safe tracking such as health tips viewed)
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS user_activity (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                activity_type TEXT NOT NULL,
                reference_id INTEGER,
                details TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            );
            """
        )

        # Useful performance indexes
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_reports_user_created ON reports (user_id, created_at DESC);"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_chat_user_id ON chat_history (user_id, id);"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_health_tips_category ON health_tips (category);"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_activity_user_type ON user_activity (user_id, activity_type, reference_id);"
        )

        # Safe category normalization for existing databases
        conn.execute(
            "UPDATE health_tips SET category = ? WHERE category = ?",
            ("Exercise", "Physical Activity"),
        )
        conn.execute(
            "UPDATE health_tips SET category = ? WHERE category = ?",
            ("Preventive Healthcare", "Preventive Care"),
        )

        # Seed any missing default health tips without duplicating existing records
        existing_tips = {
            (row["category"], row["title"])
            for row in conn.execute("SELECT category, title FROM health_tips").fetchall()
        }
        missing_tips = [
            tip for tip in DEFAULT_HEALTH_TIPS if (tip[0], tip[1]) not in existing_tips
        ]
        if missing_tips:
            conn.executemany(
                "INSERT INTO health_tips (category, title, content) VALUES (?, ?, ?)",
                missing_tips,
            )

        conn.commit()
