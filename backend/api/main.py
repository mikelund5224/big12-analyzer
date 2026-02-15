"""FastAPI REST API for Big 12 Football Analyzer."""

import csv
import io
import logging
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from db.models import get_connection, init_db, seed_teams
from analytics.rankings import (
    compute_power_rankings,
    compute_momentum_index,
    compute_sentiment_reality_divergence,
    save_rankings,
    DEFAULT_WEIGHTS,
)
from sentiment.reddit_sentiment import get_team_sentiment_scores
from sentiment.media_sentiment import get_national_perception_score

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Big 12 Football Analyzer API",
    description="Power rankings, sentiment analysis, and advanced analytics for Big 12 football",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    init_db()
    seed_teams()


# ── Teams ──────────────────────────────────────────────────────────────

@app.get("/api/teams")
def list_teams():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM teams ORDER BY name")
    teams = [dict(row) for row in cur.fetchall()]
    conn.close()
    return teams


@app.get("/api/teams/{team_id}")
def get_team(team_id: int):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM teams WHERE id = ?", (team_id,))
    team = cur.fetchone()
    if not team:
        conn.close()
        raise HTTPException(404, "Team not found")
    team = dict(team)

    # Get latest stats
    cur.execute("""
        SELECT * FROM season_stats WHERE team_id = ?
        ORDER BY season DESC, week DESC LIMIT 1
    """, (team_id,))
    stats = cur.fetchone()
    team["stats"] = dict(stats) if stats else None

    # Get recent games
    cur.execute("""
        SELECT * FROM games WHERE team_id = ?
        ORDER BY season DESC, week DESC LIMIT 12
    """, (team_id,))
    team["recent_games"] = [dict(g) for g in cur.fetchall()]

    conn.close()

    team["fan_sentiment"] = get_team_sentiment_scores(team_id)
    team["national_sentiment"] = get_national_perception_score(team_id)

    return team


# ── Power Rankings ─────────────────────────────────────────────────────

@app.get("/api/rankings")
def get_rankings(
    season: Optional[int] = None,
    stat_weight: float = Query(0.60, ge=0, le=1),
    fan_weight: float = Query(0.20, ge=0, le=1),
    national_weight: float = Query(0.20, ge=0, le=1),
):
    weights = {
        "stats": stat_weight,
        "fan_sentiment": fan_weight,
        "national_sentiment": national_weight,
    }
    # Normalize weights to sum to 1
    total = sum(weights.values())
    if total > 0:
        weights = {k: v / total for k, v in weights.items()}

    rankings = compute_power_rankings(season=season, weights=weights)

    # Add momentum index and divergence to each team
    for team in rankings:
        team["momentum_index"] = compute_momentum_index(team["team_id"], season)
        team["divergence"] = compute_sentiment_reality_divergence(
            team["team_id"],
            team["stat_score"],
            team["fan_sentiment_score"],
            team["national_sentiment_score"],
        )

    return rankings


@app.post("/api/rankings/save")
def save_current_rankings(season: Optional[int] = None, week: Optional[int] = None):
    rankings = compute_power_rankings(season=season)
    save_rankings(rankings, season, week)
    return {"status": "saved", "teams": len(rankings)}


# ── Momentum ───────────────────────────────────────────────────────────

@app.get("/api/momentum/{team_id}")
def get_momentum(team_id: int, season: Optional[int] = None):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id FROM teams WHERE id = ?", (team_id,))
    if not cur.fetchone():
        conn.close()
        raise HTTPException(404, "Team not found")
    conn.close()

    momentum = compute_momentum_index(team_id, season)
    return {"team_id": team_id, "momentum_index": momentum}


# ── Sentiment-Reality Divergence ───────────────────────────────────────

@app.get("/api/divergence")
def get_all_divergence(season: Optional[int] = None):
    rankings = compute_power_rankings(season=season)
    results = []
    for team in rankings:
        div = compute_sentiment_reality_divergence(
            team["team_id"],
            team["stat_score"],
            team["fan_sentiment_score"],
            team["national_sentiment_score"],
        )
        results.append({
            "team_id": team["team_id"],
            "team_name": team["team_name"],
            "power_rank": team["power_rank"],
            **div,
        })
    return results


# ── Week-over-Week Changes ────────────────────────────────────────────

@app.get("/api/weekly-changes")
def get_weekly_changes(season: Optional[int] = None):
    if season is None:
        season = datetime.now().year if datetime.now().month > 7 else datetime.now().year - 1

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT DISTINCT week FROM weekly_rankings
        WHERE season = ? ORDER BY week DESC LIMIT 2
    """, (season,))
    weeks = [row["week"] for row in cur.fetchall()]

    if len(weeks) < 2:
        conn.close()
        return {"message": "Not enough weekly data for comparison", "changes": []}

    current_week, prev_week = weeks[0], weeks[1]

    cur.execute("""
        SELECT wr.*, t.name as team_name FROM weekly_rankings wr
        JOIN teams t ON t.id = wr.team_id
        WHERE wr.season = ? AND wr.week = ?
    """, (season, current_week))
    current = {row["team_id"]: dict(row) for row in cur.fetchall()}

    cur.execute("""
        SELECT * FROM weekly_rankings
        WHERE season = ? AND week = ?
    """, (season, prev_week))
    previous = {row["team_id"]: dict(row) for row in cur.fetchall()}

    conn.close()

    changes = []
    for tid, cur_data in current.items():
        prev_data = previous.get(tid, {})
        changes.append({
            "team_id": tid,
            "team_name": cur_data["team_name"],
            "current_rank": cur_data["power_rank"],
            "previous_rank": prev_data.get("power_rank"),
            "rank_change": (prev_data.get("power_rank", 0) - cur_data["power_rank"])
                           if prev_data.get("power_rank") else 0,
            "composite_delta": round(
                cur_data["composite_score"] - prev_data.get("composite_score", 0), 2
            ),
            "stat_delta": round(
                cur_data["stat_score"] - prev_data.get("stat_score", 0), 2
            ),
            "fan_sentiment_delta": round(
                cur_data["fan_sentiment_score"] - prev_data.get("fan_sentiment_score", 0), 2
            ),
            "national_sentiment_delta": round(
                cur_data["national_sentiment_score"] - prev_data.get("national_sentiment_score", 0), 2
            ),
        })

    changes.sort(key=lambda x: abs(x["composite_delta"]), reverse=True)
    return {"current_week": current_week, "previous_week": prev_week, "changes": changes}


# ── Matchup Comparison ─────────────────────────────────────────────────

@app.get("/api/matchup/{team1_id}/{team2_id}")
def compare_teams(team1_id: int, team2_id: int, season: Optional[int] = None):
    conn = get_connection()
    cur = conn.cursor()

    teams_data = {}
    for tid in [team1_id, team2_id]:
        cur.execute("SELECT * FROM teams WHERE id = ?", (tid,))
        team = cur.fetchone()
        if not team:
            conn.close()
            raise HTTPException(404, f"Team {tid} not found")
        teams_data[tid] = dict(team)

    conn.close()

    rankings = compute_power_rankings(season=season)
    rank_map = {t["team_id"]: t for t in rankings}

    result = {}
    for tid in [team1_id, team2_id]:
        team_rank = rank_map.get(tid, {})
        result[f"team_{tid}"] = {
            **teams_data[tid],
            "power_rank": team_rank.get("power_rank"),
            "composite_score": team_rank.get("composite_score", 0),
            "stat_score": team_rank.get("stat_score", 0),
            "fan_sentiment_score": team_rank.get("fan_sentiment_score", 0),
            "national_sentiment_score": team_rank.get("national_sentiment_score", 0),
            "momentum_index": compute_momentum_index(tid, season),
            "record": f"{team_rank.get('wins', 0)}-{team_rank.get('losses', 0)}",
            "stats": team_rank.get("stats", {}),
            "divergence": compute_sentiment_reality_divergence(
                tid,
                team_rank.get("stat_score", 0),
                team_rank.get("fan_sentiment_score", 0),
                team_rank.get("national_sentiment_score", 0),
            ),
        }

    # Compute edge
    t1 = result[f"team_{team1_id}"]
    t2 = result[f"team_{team2_id}"]
    edge = t1["composite_score"] - t2["composite_score"]

    result["edge"] = {
        "favored_team_id": team1_id if edge > 0 else team2_id,
        "margin": round(abs(edge), 2),
        "stat_edge": round(t1["stat_score"] - t2["stat_score"], 2),
        "sentiment_edge": round(
            (t1["fan_sentiment_score"] + t1["national_sentiment_score"]) / 2
            - (t2["fan_sentiment_score"] + t2["national_sentiment_score"]) / 2, 2
        ),
        "momentum_edge": round(t1["momentum_index"] - t2["momentum_index"], 2),
    }

    return result


# ── Sentiment Detail ───────────────────────────────────────────────────

@app.get("/api/sentiment/{team_id}/posts")
def get_sentiment_posts(team_id: int, limit: int = Query(50, le=200)):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT * FROM sentiment_posts
        WHERE team_id = ?
        ORDER BY posted_at DESC LIMIT ?
    """, (team_id, limit))
    posts = [dict(r) for r in cur.fetchall()]
    conn.close()
    return posts


@app.get("/api/sentiment/{team_id}/media")
def get_media_articles(team_id: int, limit: int = Query(50, le=200)):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT * FROM media_articles
        WHERE team_id = ?
        ORDER BY published_at DESC LIMIT ?
    """, (team_id, limit))
    articles = [dict(r) for r in cur.fetchall()]
    conn.close()
    return articles


@app.get("/api/sentiment/fan-vs-national")
def fan_vs_national():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, name, primary_color FROM teams ORDER BY name")
    teams = cur.fetchall()
    conn.close()

    result = []
    for team in teams:
        fan = get_team_sentiment_scores(team["id"])
        media = get_national_perception_score(team["id"])
        fan_score = (fan["avg_30d"] + 1) / 2 * 100
        national_score = (media["score"] + 1) / 2 * 100
        result.append({
            "team_id": team["id"],
            "team_name": team["name"],
            "primary_color": team["primary_color"],
            "fan_sentiment": round(fan_score, 2),
            "national_sentiment": round(national_score, 2),
            "gap": round(fan_score - national_score, 2),
        })

    result.sort(key=lambda x: abs(x["gap"]), reverse=True)
    return result


# ── Sentiment Trend ────────────────────────────────────────────────────

@app.get("/api/sentiment/{team_id}/trend")
def get_sentiment_trend(team_id: int, days: int = Query(30, le=90)):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT DATE(posted_at) as date,
               AVG(sentiment_compound) as avg_sentiment,
               COUNT(*) as post_count
        FROM sentiment_posts
        WHERE team_id = ? AND posted_at >= datetime('now', ?)
        GROUP BY DATE(posted_at)
        ORDER BY date
    """, (team_id, f"-{days} days"))
    fan_trend = [dict(r) for r in cur.fetchall()]

    cur.execute("""
        SELECT DATE(published_at) as date,
               AVG(sentiment_compound) as avg_sentiment,
               COUNT(*) as article_count
        FROM media_articles
        WHERE team_id = ? AND published_at >= datetime('now', ?)
        GROUP BY DATE(published_at)
        ORDER BY date
    """, (team_id, f"-{days} days"))
    media_trend = [dict(r) for r in cur.fetchall()]

    conn.close()
    return {"fan_trend": fan_trend, "media_trend": media_trend}


# ── Export ─────────────────────────────────────────────────────────────

@app.get("/api/export/json")
def export_json(season: Optional[int] = None):
    rankings = compute_power_rankings(season=season)
    for team in rankings:
        team["momentum_index"] = compute_momentum_index(team["team_id"], season)
        team["divergence"] = compute_sentiment_reality_divergence(
            team["team_id"], team["stat_score"],
            team["fan_sentiment_score"], team["national_sentiment_score"],
        )
    return rankings


@app.get("/api/export/csv")
def export_csv(season: Optional[int] = None):
    rankings = compute_power_rankings(season=season)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Rank", "Team", "Record", "Composite Score", "Stat Score",
        "Fan Sentiment", "National Sentiment", "Momentum Index",
        "Rank Change", "Divergence", "PPG", "PAPG",
    ])

    for team in rankings:
        momentum = compute_momentum_index(team["team_id"], season)
        div = compute_sentiment_reality_divergence(
            team["team_id"], team["stat_score"],
            team["fan_sentiment_score"], team["national_sentiment_score"],
        )
        writer.writerow([
            team["power_rank"], team["team_name"],
            f"{team['wins']}-{team['losses']}",
            team["composite_score"], team["stat_score"],
            team["fan_sentiment_score"], team["national_sentiment_score"],
            momentum, team["rank_change"],
            div["divergence_label"],
            team["stats"].get("points_per_game", 0),
            team["stats"].get("points_allowed_per_game", 0),
        ])

    output.seek(0)
    return StreamingResponse(
        output,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=big12_rankings.csv"},
    )
