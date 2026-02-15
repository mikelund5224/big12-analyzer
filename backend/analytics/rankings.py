"""Power rankings, momentum index, and sentiment-reality divergence."""

import logging
from datetime import datetime
from db.models import get_connection
from sentiment.reddit_sentiment import get_team_sentiment_scores
from sentiment.media_sentiment import get_national_perception_score

logger = logging.getLogger(__name__)

DEFAULT_WEIGHTS = {
    "stats": 0.60,
    "fan_sentiment": 0.20,
    "national_sentiment": 0.20,
}


def _normalize(value: float, min_val: float, max_val: float) -> float:
    """Normalize a value to 0-100 scale."""
    if max_val == min_val:
        return 50.0
    return max(0, min(100, ((value - min_val) / (max_val - min_val)) * 100))


def compute_stat_score(stats: dict) -> float:
    """Compute a 0-100 statistical score from raw stats."""
    win_pct = stats["wins"] / max(stats["wins"] + stats["losses"], 1) * 40
    ppg_score = min(stats.get("points_per_game", 0) / 50 * 20, 20)
    def_score = max(0, 20 - stats.get("points_allowed_per_game", 30) / 50 * 20)
    margin_score = max(0, min(10, (stats.get("turnover_margin", 0) + 2) / 4 * 10))
    sp_score = max(0, min(10, (stats.get("sp_plus_rating", 0) + 15) / 30 * 10))

    return round(win_pct + ppg_score + def_score + margin_score + sp_score, 2)


def compute_power_rankings(season: int = None, weights: dict = None):
    """Compute composite power rankings for all Big 12 teams."""
    if season is None:
        season = datetime.now().year if datetime.now().month > 7 else datetime.now().year - 1
    if weights is None:
        weights = DEFAULT_WEIGHTS

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT id, name FROM teams")
    teams = cur.fetchall()

    rankings_data = []

    for team in teams:
        team_id = team["id"]
        team_name = team["name"]

        # Get latest stats
        cur.execute("""
            SELECT * FROM season_stats WHERE team_id = ? AND season = ?
            ORDER BY week DESC LIMIT 1
        """, (team_id, season))
        stats_row = cur.fetchone()

        if stats_row:
            stats = dict(stats_row)
        else:
            stats = {"wins": 0, "losses": 0, "points_per_game": 0,
                     "points_allowed_per_game": 0, "turnover_margin": 0,
                     "sp_plus_rating": 0, "strength_of_schedule": 0}

        stat_score = compute_stat_score(stats)

        # Fan sentiment (scale from -1..1 to 0..100)
        fan_data = get_team_sentiment_scores(team_id)
        fan_score = (fan_data["avg_30d"] + 1) / 2 * 100

        # National sentiment
        media_data = get_national_perception_score(team_id)
        national_score = (media_data["score"] + 1) / 2 * 100

        composite = (
            stat_score * weights["stats"]
            + fan_score * weights["fan_sentiment"]
            + national_score * weights["national_sentiment"]
        )

        rankings_data.append({
            "team_id": team_id,
            "team_name": team_name,
            "wins": stats.get("wins", 0),
            "losses": stats.get("losses", 0),
            "stat_score": round(stat_score, 2),
            "fan_sentiment_score": round(fan_score, 2),
            "national_sentiment_score": round(national_score, 2),
            "composite_score": round(composite, 2),
            "fan_data": fan_data,
            "media_data": media_data,
            "stats": {k: stats.get(k, 0) for k in [
                "points_per_game", "points_allowed_per_game",
                "yards_per_game", "yards_allowed_per_game",
                "turnover_margin", "strength_of_schedule", "sp_plus_rating"
            ]},
        })

    # Sort by composite score
    rankings_data.sort(key=lambda x: x["composite_score"], reverse=True)

    # Assign ranks
    for i, team in enumerate(rankings_data):
        team["power_rank"] = i + 1

    # Get previous rankings for delta
    cur.execute("""
        SELECT team_id, power_rank FROM weekly_rankings
        WHERE season = ? AND week = (
            SELECT MAX(week) FROM weekly_rankings WHERE season = ?
        )
    """, (season, season))
    prev_ranks = {row["team_id"]: row["power_rank"] for row in cur.fetchall()}

    for team in rankings_data:
        prev = prev_ranks.get(team["team_id"])
        team["prev_power_rank"] = prev
        team["rank_change"] = (prev - team["power_rank"]) if prev else 0

    conn.close()
    return rankings_data


def save_rankings(rankings: list, season: int = None, week: int = None):
    """Persist computed rankings to the database."""
    if season is None:
        season = datetime.now().year if datetime.now().month > 7 else datetime.now().year - 1
    if week is None:
        week = datetime.now().isocalendar()[1]

    conn = get_connection()
    cur = conn.cursor()

    for team in rankings:
        cur.execute("""
            INSERT OR REPLACE INTO weekly_rankings
            (team_id, season, week, composite_score, stat_score,
             fan_sentiment_score, national_sentiment_score,
             power_rank, prev_power_rank)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (team["team_id"], season, week,
              team["composite_score"], team["stat_score"],
              team["fan_sentiment_score"], team["national_sentiment_score"],
              team["power_rank"], team.get("prev_power_rank")))

    conn.commit()
    conn.close()


def compute_momentum_index(team_id: int, season: int = None) -> float:
    """Compute momentum index based on recent performance + sentiment trajectory."""
    if season is None:
        season = datetime.now().year if datetime.now().month > 7 else datetime.now().year - 1

    conn = get_connection()
    cur = conn.cursor()

    # Recent game results (last 3 games)
    cur.execute("""
        SELECT result, team_score, opponent_score FROM games
        WHERE team_id = ? AND season = ?
        ORDER BY week DESC LIMIT 3
    """, (team_id, season))
    recent_games = cur.fetchall()

    game_momentum = 0
    for i, game in enumerate(recent_games):
        weight = 3 - i  # Most recent game weighted highest
        if game["result"] == "W":
            margin = (game["team_score"] or 0) - (game["opponent_score"] or 0)
            game_momentum += weight * min(margin / 14, 1)  # cap at 14-pt margin
        elif game["result"] == "L":
            margin = (game["opponent_score"] or 0) - (game["team_score"] or 0)
            game_momentum -= weight * min(margin / 14, 1)

    game_momentum = game_momentum / 6  # Normalize to -1 to 1

    # Sentiment trajectory (7d vs 30d)
    fan_data = get_team_sentiment_scores(team_id)
    sentiment_trend = fan_data["avg_7d"] - fan_data["avg_30d"]

    # Ranking trajectory
    cur.execute("""
        SELECT composite_score FROM weekly_rankings
        WHERE team_id = ? AND season = ?
        ORDER BY week DESC LIMIT 3
    """, (team_id, season))
    rank_history = [r["composite_score"] for r in cur.fetchall()]
    conn.close()

    rank_trend = 0
    if len(rank_history) >= 2:
        rank_trend = (rank_history[0] - rank_history[-1]) / max(abs(rank_history[-1]), 1)

    # Composite momentum: 50% game performance, 30% sentiment trend, 20% ranking trend
    momentum = (
        game_momentum * 0.5
        + sentiment_trend * 0.3
        + rank_trend * 0.2
    )

    return round(max(-1, min(1, momentum)) * 100, 2)


def compute_sentiment_reality_divergence(team_id: int, stat_score: float,
                                          fan_score: float, national_score: float) -> dict:
    """Flag teams where perception diverges from statistical performance."""
    perception = (fan_score + national_score) / 2
    stat_normalized = stat_score

    divergence = perception - stat_normalized
    fan_national_gap = fan_score - national_score

    label = "neutral"
    if divergence > 15:
        label = "overrated"
    elif divergence < -15:
        label = "underrated"

    media_label = "aligned"
    if fan_national_gap > 15:
        media_label = "fans_higher"
    elif fan_national_gap < -15:
        media_label = "media_higher"

    return {
        "perception_score": round(perception, 2),
        "stat_score": round(stat_normalized, 2),
        "divergence": round(divergence, 2),
        "divergence_label": label,
        "fan_national_gap": round(fan_national_gap, 2),
        "fan_national_label": media_label,
    }
