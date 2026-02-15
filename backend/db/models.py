"""SQLite database models and initialization for Big 12 Analyzer."""

import sqlite3
import os
from pathlib import Path

DB_PATH = os.environ.get("DB_PATH", str(Path(__file__).parent / "big12.db"))


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.executescript("""
    CREATE TABLE IF NOT EXISTS teams (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        abbreviation TEXT NOT NULL,
        mascot TEXT,
        primary_color TEXT NOT NULL,
        secondary_color TEXT,
        subreddit TEXT,
        conference TEXT DEFAULT 'Big 12'
    );

    CREATE TABLE IF NOT EXISTS games (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        season INTEGER NOT NULL,
        week INTEGER NOT NULL,
        date TEXT,
        team_id INTEGER NOT NULL REFERENCES teams(id),
        opponent TEXT NOT NULL,
        is_home INTEGER NOT NULL DEFAULT 1,
        team_score INTEGER,
        opponent_score INTEGER,
        result TEXT,  -- W, L, or null if not yet played
        is_conference INTEGER DEFAULT 0,
        UNIQUE(season, week, team_id, opponent)
    );

    CREATE TABLE IF NOT EXISTS season_stats (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        team_id INTEGER NOT NULL REFERENCES teams(id),
        season INTEGER NOT NULL,
        week INTEGER NOT NULL,
        wins INTEGER DEFAULT 0,
        losses INTEGER DEFAULT 0,
        points_per_game REAL DEFAULT 0,
        points_allowed_per_game REAL DEFAULT 0,
        yards_per_game REAL DEFAULT 0,
        yards_allowed_per_game REAL DEFAULT 0,
        turnover_margin REAL DEFAULT 0,
        strength_of_schedule REAL DEFAULT 0,
        sp_plus_rating REAL DEFAULT 0,
        updated_at TEXT DEFAULT (datetime('now')),
        UNIQUE(team_id, season, week)
    );

    CREATE TABLE IF NOT EXISTS weekly_rankings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        team_id INTEGER NOT NULL REFERENCES teams(id),
        season INTEGER NOT NULL,
        week INTEGER NOT NULL,
        composite_score REAL DEFAULT 0,
        stat_score REAL DEFAULT 0,
        fan_sentiment_score REAL DEFAULT 0,
        national_sentiment_score REAL DEFAULT 0,
        momentum_index REAL DEFAULT 0,
        power_rank INTEGER,
        prev_power_rank INTEGER,
        updated_at TEXT DEFAULT (datetime('now')),
        UNIQUE(team_id, season, week)
    );

    CREATE TABLE IF NOT EXISTS sentiment_posts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        team_id INTEGER NOT NULL REFERENCES teams(id),
        source TEXT NOT NULL,        -- 'reddit', 'twitter', etc.
        subreddit TEXT,
        post_id TEXT UNIQUE,
        title TEXT,
        body TEXT,
        author TEXT,
        score INTEGER DEFAULT 0,
        sentiment_compound REAL DEFAULT 0,
        sentiment_pos REAL DEFAULT 0,
        sentiment_neg REAL DEFAULT 0,
        sentiment_neu REAL DEFAULT 0,
        sentiment_label TEXT,        -- 'positive', 'negative', 'neutral'
        posted_at TEXT,
        collected_at TEXT DEFAULT (datetime('now'))
    );

    CREATE TABLE IF NOT EXISTS media_articles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        team_id INTEGER NOT NULL REFERENCES teams(id),
        source TEXT NOT NULL,        -- 'espn', 'the_athletic', '247sports', 'cbs_sports'
        url TEXT UNIQUE,
        headline TEXT NOT NULL,
        snippet TEXT,
        sentiment_compound REAL DEFAULT 0,
        sentiment_pos REAL DEFAULT 0,
        sentiment_neg REAL DEFAULT 0,
        sentiment_neu REAL DEFAULT 0,
        sentiment_label TEXT,
        published_at TEXT,
        collected_at TEXT DEFAULT (datetime('now'))
    );

    CREATE INDEX IF NOT EXISTS idx_games_team_season ON games(team_id, season);
    CREATE INDEX IF NOT EXISTS idx_stats_team_season ON season_stats(team_id, season, week);
    CREATE INDEX IF NOT EXISTS idx_rankings_season_week ON weekly_rankings(season, week);
    CREATE INDEX IF NOT EXISTS idx_sentiment_team ON sentiment_posts(team_id, collected_at);
    CREATE INDEX IF NOT EXISTS idx_media_team ON media_articles(team_id, collected_at);
    """)

    conn.commit()
    conn.close()


BIG12_TEAMS = [
    {"name": "Arizona", "abbreviation": "ARIZ", "mascot": "Wildcats", "primary_color": "#CC0033", "secondary_color": "#003366", "subreddit": "ArizonaWildcats"},
    {"name": "Arizona State", "abbreviation": "ASU", "mascot": "Sun Devils", "primary_color": "#8C1D40", "secondary_color": "#FFC627", "subreddit": "sundevils"},
    {"name": "BYU", "abbreviation": "BYU", "mascot": "Cougars", "primary_color": "#002E5D", "secondary_color": "#FFFFFF", "subreddit": "BYUcougars"},
    {"name": "Baylor", "abbreviation": "BAY", "mascot": "Bears", "primary_color": "#154734", "secondary_color": "#FFB81C", "subreddit": "baylor"},
    {"name": "Cincinnati", "abbreviation": "CIN", "mascot": "Bearcats", "primary_color": "#E00122", "secondary_color": "#000000", "subreddit": "GoBearcats"},
    {"name": "Colorado", "abbreviation": "COL", "mascot": "Buffaloes", "primary_color": "#CFB87C", "secondary_color": "#000000", "subreddit": "CUBuffs"},
    {"name": "Houston", "abbreviation": "HOU", "mascot": "Cougars", "primary_color": "#C8102E", "secondary_color": "#FFFFFF", "subreddit": "UniversityOfHouston"},
    {"name": "Iowa State", "abbreviation": "ISU", "mascot": "Cyclones", "primary_color": "#C8102E", "secondary_color": "#F1BE48", "subreddit": "cycloNE"},
    {"name": "Kansas", "abbreviation": "KU", "mascot": "Jayhawks", "primary_color": "#0051BA", "secondary_color": "#E8000D", "subreddit": "Jayhawks"},
    {"name": "Kansas State", "abbreviation": "KSU", "mascot": "Wildcats", "primary_color": "#512888", "secondary_color": "#FFFFFF", "subreddit": "KState"},
    {"name": "Oklahoma State", "abbreviation": "OKST", "mascot": "Cowboys", "primary_color": "#FF7300", "secondary_color": "#000000", "subreddit": "OKState"},
    {"name": "Oregon State", "abbreviation": "ORST", "mascot": "Beavers", "primary_color": "#DC4405", "secondary_color": "#000000", "subreddit": "OregonStateUniv"},
    {"name": "TCU", "abbreviation": "TCU", "mascot": "Horned Frogs", "primary_color": "#4D1979", "secondary_color": "#FFFFFF", "subreddit": "TCU"},
    {"name": "Texas Tech", "abbreviation": "TTU", "mascot": "Red Raiders", "primary_color": "#CC0000", "secondary_color": "#000000", "subreddit": "TexasTech"},
    {"name": "UCF", "abbreviation": "UCF", "mascot": "Knights", "primary_color": "#BA9B37", "secondary_color": "#000000", "subreddit": "ucf"},
    {"name": "Utah", "abbreviation": "UTAH", "mascot": "Utes", "primary_color": "#CC0000", "secondary_color": "#FFFFFF", "subreddit": "UofU"},
    {"name": "Washington State", "abbreviation": "WSU", "mascot": "Cougars", "primary_color": "#981E32", "secondary_color": "#5E6A71", "subreddit": "wsu"},
    {"name": "West Virginia", "abbreviation": "WVU", "mascot": "Mountaineers", "primary_color": "#002855", "secondary_color": "#EAAA00", "subreddit": "WVU"},
]


def seed_teams():
    conn = get_connection()
    cur = conn.cursor()
    for team in BIG12_TEAMS:
        cur.execute("""
            INSERT OR IGNORE INTO teams (name, abbreviation, mascot, primary_color, secondary_color, subreddit)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (team["name"], team["abbreviation"], team["mascot"],
              team["primary_color"], team["secondary_color"], team["subreddit"]))
    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    seed_teams()
    print("Database initialized and teams seeded.")
