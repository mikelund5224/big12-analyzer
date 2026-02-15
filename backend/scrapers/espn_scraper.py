"""Scrape team stats from ESPN's public API endpoints."""

import logging
import time
from datetime import datetime
import requests

from db.models import get_connection, BIG12_TEAMS

logger = logging.getLogger(__name__)

ESPN_API = "https://site.api.espn.com/apis/site/v2/sports/football/college-football"

ESPN_TEAM_IDS = {
    "Arizona": 12, "Arizona State": 9, "BYU": 252, "Baylor": 239,
    "Cincinnati": 2132, "Colorado": 38, "Houston": 248, "Iowa State": 66,
    "Kansas": 2305, "Kansas State": 2306, "Oklahoma State": 197,
    "Oregon State": 204, "TCU": 2628, "Texas Tech": 2641, "UCF": 2116,
    "Utah": 254, "Washington State": 265, "West Virginia": 277,
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}


def scrape_espn_stats(season: int = None):
    """Pull team records and stats from ESPN's public API."""
    if season is None:
        season = datetime.now().year if datetime.now().month > 7 else datetime.now().year - 1

    conn = get_connection()
    cur = conn.cursor()

    for team_info in BIG12_TEAMS:
        team_name = team_info["name"]
        espn_id = ESPN_TEAM_IDS.get(team_name)
        if not espn_id:
            continue

        try:
            url = f"{ESPN_API}/teams/{espn_id}"
            resp = requests.get(url, headers=HEADERS, timeout=10,
                                params={"enable": "roster,projection,stats"})
            resp.raise_for_status()
            data = resp.json()

            cur.execute("SELECT id FROM teams WHERE name = ?", (team_name,))
            row = cur.fetchone()
            if not row:
                continue
            team_id = row["id"]

            team_data = data.get("team", {})
            record_data = team_data.get("record", {})
            items = record_data.get("items", [])

            wins, losses = 0, 0
            if items:
                summary = items[0].get("summary", "0-0")
                parts = summary.split("-")
                if len(parts) >= 2:
                    wins, losses = int(parts[0]), int(parts[1])

            logger.info(f"ESPN: {team_name} record={wins}-{losses}")

            # Update the stats if we got data from ESPN but not sports-reference
            cur.execute("""
                SELECT id FROM season_stats WHERE team_id = ? AND season = ?
            """, (team_id, season))
            existing = cur.fetchone()

            if not existing:
                cur.execute("""
                    INSERT INTO season_stats (team_id, season, week, wins, losses)
                    VALUES (?, ?, 1, ?, ?)
                """, (team_id, season, wins, losses))

            conn.commit()

        except Exception as e:
            logger.error(f"ESPN error for {team_name}: {e}")

        time.sleep(1)

    # Fetch scoreboard for recent games
    try:
        url = f"{ESPN_API}/scoreboard"
        resp = requests.get(url, headers=HEADERS, timeout=10,
                            params={"groups": "4", "limit": 50})
        resp.raise_for_status()
        data = resp.json()
        events = data.get("events", [])
        logger.info(f"ESPN scoreboard: {len(events)} events found")
    except Exception as e:
        logger.error(f"ESPN scoreboard error: {e}")

    conn.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    scrape_espn_stats()
