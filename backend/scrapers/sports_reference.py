"""Scrape team stats from Sports Reference (sports-reference.com/cfb)."""

import logging
import time
import re
from datetime import datetime
from bs4 import BeautifulSoup
import requests

from db.models import get_connection, BIG12_TEAMS

logger = logging.getLogger(__name__)

BASE_URL = "https://www.sports-reference.com/cfb"

TEAM_SLUG_MAP = {
    "Arizona": "arizona",
    "Arizona State": "arizona-state",
    "BYU": "brigham-young",
    "Baylor": "baylor",
    "Cincinnati": "cincinnati",
    "Colorado": "colorado",
    "Houston": "houston",
    "Iowa State": "iowa-state",
    "Kansas": "kansas",
    "Kansas State": "kansas-state",
    "Oklahoma State": "oklahoma-state",
    "Oregon State": "oregon-state",
    "TCU": "texas-christian",
    "Texas Tech": "texas-tech",
    "UCF": "central-florida",
    "Utah": "utah",
    "Washington State": "washington-state",
    "West Virginia": "west-virginia",
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}


def _parse_record(text: str):
    """Parse a record string like '8-4' into wins, losses."""
    match = re.match(r"(\d+)-(\d+)", text.strip())
    if match:
        return int(match.group(1)), int(match.group(2))
    return 0, 0


def scrape_team_stats(season: int = None):
    """Scrape season stats for all Big 12 teams from Sports Reference."""
    if season is None:
        season = datetime.now().year if datetime.now().month > 7 else datetime.now().year - 1

    conn = get_connection()
    cur = conn.cursor()

    for team_info in BIG12_TEAMS:
        team_name = team_info["name"]
        slug = TEAM_SLUG_MAP.get(team_name)
        if not slug:
            logger.warning(f"No slug for {team_name}, skipping")
            continue

        url = f"{BASE_URL}/schools/{slug}/{season}.html"
        logger.info(f"Scraping {team_name} from {url}")

        try:
            resp = requests.get(url, headers=HEADERS, timeout=15)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")

            cur.execute("SELECT id FROM teams WHERE name = ?", (team_name,))
            row = cur.fetchone()
            if not row:
                continue
            team_id = row["id"]

            wins, losses = 0, 0
            meta = soup.select_one("#meta")
            if meta:
                for p in meta.find_all("p"):
                    text = p.get_text()
                    if "Record:" in text:
                        rec_match = re.search(r"(\d+)-(\d+)", text)
                        if rec_match:
                            wins, losses = int(rec_match.group(1)), int(rec_match.group(2))

            # Parse schedule/results table for game-level data
            schedule_table = soup.select_one("#schedule")
            total_points_for = 0
            total_points_against = 0
            games_played = 0
            max_week = 0

            if schedule_table:
                rows = schedule_table.select("tbody tr:not(.thead)")
                for r in rows:
                    cols = r.find_all(["td", "th"])
                    if len(cols) < 8:
                        continue
                    week_text = cols[0].get_text(strip=True)
                    if not week_text.isdigit():
                        continue
                    week = int(week_text)
                    max_week = max(max_week, week)

                    date_text = cols[1].get_text(strip=True)
                    opponent_text = ""
                    is_home = 1
                    team_score_text = ""
                    opp_score_text = ""
                    result_text = ""

                    for td in r.find_all("td"):
                        data_stat = td.get("data-stat", "")
                        if data_stat == "opp_name":
                            opponent_text = td.get_text(strip=True)
                        elif data_stat == "game_location":
                            loc = td.get_text(strip=True)
                            if loc == "@":
                                is_home = 0
                            elif loc == "N":
                                is_home = 0
                        elif data_stat == "pts":
                            team_score_text = td.get_text(strip=True)
                        elif data_stat == "opp_pts":
                            opp_score_text = td.get_text(strip=True)
                        elif data_stat == "game_result":
                            result_text = td.get_text(strip=True)

                    if team_score_text.isdigit() and opp_score_text.isdigit():
                        t_score = int(team_score_text)
                        o_score = int(opp_score_text)
                        total_points_for += t_score
                        total_points_against += o_score
                        games_played += 1

                        result_code = None
                        if result_text.startswith("W"):
                            result_code = "W"
                        elif result_text.startswith("L"):
                            result_code = "L"

                        # Clean opponent name
                        opponent_clean = re.sub(r"\(\d+\)\s*", "", opponent_text).strip()

                        cur.execute("""
                            INSERT OR REPLACE INTO games
                            (season, week, date, team_id, opponent, is_home, team_score, opponent_score, result)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """, (season, week, date_text, team_id, opponent_clean,
                              is_home, t_score, o_score, result_code))

            ppg = total_points_for / games_played if games_played else 0
            papg = total_points_against / games_played if games_played else 0
            current_week = max_week if max_week else 1

            cur.execute("""
                INSERT OR REPLACE INTO season_stats
                (team_id, season, week, wins, losses, points_per_game, points_allowed_per_game)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (team_id, season, current_week, wins, losses, round(ppg, 1), round(papg, 1)))

            conn.commit()
            logger.info(f"  {team_name}: {wins}-{losses}, PPG={ppg:.1f}, PAPG={papg:.1f}")

        except Exception as e:
            logger.error(f"Error scraping {team_name}: {e}")

        time.sleep(3)  # Rate limit

    conn.close()


def scrape_conference_stats(season: int = None):
    """Scrape Big 12 conference standings page for extra stats."""
    if season is None:
        season = datetime.now().year if datetime.now().month > 7 else datetime.now().year - 1

    url = f"{BASE_URL}/conferences/big-12/{season}.html"
    logger.info(f"Scraping conference page: {url}")

    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        conn = get_connection()
        cur = conn.cursor()

        overall_table = soup.select_one("#overall")
        if overall_table:
            for row in overall_table.select("tbody tr:not(.thead)"):
                school_cell = row.select_one("[data-stat='school_name']")
                if not school_cell:
                    continue
                school_name = school_cell.get_text(strip=True)

                # Map to our team names
                matched_team = None
                for t in BIG12_TEAMS:
                    if t["name"].lower() in school_name.lower() or school_name.lower() in t["name"].lower():
                        matched_team = t["name"]
                        break
                if not matched_team:
                    continue

                cur.execute("SELECT id FROM teams WHERE name = ?", (matched_team,))
                team_row = cur.fetchone()
                if not team_row:
                    continue
                team_id = team_row["id"]

                srs_cell = row.select_one("[data-stat='srs']")
                sos_cell = row.select_one("[data-stat='sos']")

                srs = float(srs_cell.get_text(strip=True) or 0) if srs_cell else 0
                sos = float(sos_cell.get_text(strip=True) or 0) if sos_cell else 0

                cur.execute("""
                    UPDATE season_stats SET strength_of_schedule = ?, sp_plus_rating = ?
                    WHERE team_id = ? AND season = ?
                """, (sos, srs, team_id, season))

        conn.commit()
        conn.close()

    except Exception as e:
        logger.error(f"Error scraping conference stats: {e}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    scrape_team_stats()
    scrape_conference_stats()
