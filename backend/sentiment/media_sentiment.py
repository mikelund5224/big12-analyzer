"""National media sentiment analysis — ESPN, The Athletic, 247Sports, CBS Sports."""

import logging
import random
import re
import time
from datetime import datetime, timedelta

import requests
from bs4 import BeautifulSoup
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

from db.models import get_connection, BIG12_TEAMS

logger = logging.getLogger(__name__)
analyzer = SentimentIntensityAnalyzer()

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}

MEDIA_SOURCES = {
    "espn": {
        "base_url": "https://www.espn.com/college-football/",
        "search_url": "https://site.api.espn.com/apis/search/v2",
    },
    "247sports": {
        "base_url": "https://247sports.com/college/",
    },
    "cbs_sports": {
        "base_url": "https://www.cbssports.com/college-football/",
    },
}


def _label_sentiment(compound: float) -> str:
    if compound >= 0.05:
        return "positive"
    elif compound <= -0.05:
        return "negative"
    return "neutral"


def _analyze_headline(text: str) -> dict:
    scores = analyzer.polarity_scores(text)
    return {
        "compound": scores["compound"],
        "pos": scores["pos"],
        "neg": scores["neg"],
        "neu": scores["neu"],
        "label": _label_sentiment(scores["compound"]),
    }


def scrape_espn_headlines():
    """Scrape ESPN headlines mentioning Big 12 teams."""
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT id, name FROM teams")
    teams = {row["name"]: row["id"] for row in cur.fetchall()}

    for team_name, team_id in teams.items():
        try:
            url = MEDIA_SOURCES["espn"]["search_url"]
            resp = requests.get(url, headers=HEADERS, timeout=10, params={
                "query": f"{team_name} football",
                "type": "article",
                "sport": "college-football",
                "limit": 10,
            })
            if resp.status_code == 200:
                data = resp.json()
                results = data.get("results", [])
                for result in results:
                    articles = result.get("contents", [])
                    for article in articles:
                        headline = article.get("title", "")
                        snippet = article.get("description", "")
                        article_url = article.get("links", {}).get("web", {}).get("href", "")

                        if not headline:
                            continue

                        text = f"{headline} {snippet}"
                        sentiment = _analyze_headline(text)

                        cur.execute("""
                            INSERT OR IGNORE INTO media_articles
                            (team_id, source, url, headline, snippet,
                             sentiment_compound, sentiment_pos, sentiment_neg, sentiment_neu,
                             sentiment_label, published_at)
                            VALUES (?, 'espn', ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """, (team_id, article_url or f"espn_{team_id}_{hash(headline)}",
                              headline, snippet[:500],
                              sentiment["compound"], sentiment["pos"],
                              sentiment["neg"], sentiment["neu"],
                              sentiment["label"], datetime.now().isoformat()))
            time.sleep(1)
        except Exception as e:
            logger.error(f"ESPN scrape error for {team_name}: {e}")

    conn.commit()
    conn.close()


def generate_sample_media_data():
    """Generate realistic sample media sentiment data."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, name FROM teams")
    teams = cur.fetchall()

    now = datetime.now()

    headline_templates = [
        ("positive", [
            "{team} emerges as Big 12 contender",
            "Why {team} could be this year's Cinderella story",
            "{team}'s offense is among the nation's best",
            "Coach earns praise for {team} turnaround",
            "{team} recruiting haul signals bright future",
            "{team} continues to impress in Big 12 play",
        ]),
        ("negative", [
            "{team} struggles continue in conference play",
            "Where did it go wrong for {team}?",
            "{team} faces uphill battle in Big 12",
            "Concerns mount for {team} after tough loss",
            "{team} defense exposed in recent games",
            "Is {team}'s coaching staff on the hot seat?",
        ]),
        ("neutral", [
            "{team} prepares for crucial Big 12 matchup",
            "Big 12 preview: What to expect from {team}",
            "{team} looks to build on recent momentum",
            "Breaking down {team}'s path through the Big 12",
            "{team} injury report ahead of weekend",
            "Analyzing {team}'s strengths and weaknesses",
        ]),
    ]

    sources = ["espn", "the_athletic", "247sports", "cbs_sports"]

    for team in teams:
        team_id, team_name = team["id"], team["name"]
        for i in range(20):
            days_ago = random.randint(0, 30)
            published_at = (now - timedelta(days=days_ago)).isoformat()
            source = random.choice(sources)

            # Weight sentiment based on randomness
            category = random.choices(
                ["positive", "negative", "neutral"],
                weights=[0.4, 0.3, 0.3]
            )[0]

            templates = [t for cat, ts in headline_templates if cat == category for t in ts]
            headline = random.choice(templates).format(team=team_name)
            sentiment = _analyze_headline(headline)

            cur.execute("""
                INSERT OR IGNORE INTO media_articles
                (team_id, source, url, headline, snippet,
                 sentiment_compound, sentiment_pos, sentiment_neg, sentiment_neu,
                 sentiment_label, published_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (team_id, source,
                  f"https://{source}.com/sample_{team_id}_{i}",
                  headline, headline,
                  sentiment["compound"], sentiment["pos"],
                  sentiment["neg"], sentiment["neu"],
                  sentiment["label"], published_at))

    conn.commit()
    conn.close()
    logger.info("Sample media sentiment data generated.")


def collect_media_sentiment():
    """Main entry point: try real scraping, fall back to samples."""
    logger.info("Collecting national media sentiment...")
    try:
        scrape_espn_headlines()
    except Exception as e:
        logger.warning(f"Live media scraping failed: {e}")

    # Check if we got any data
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) as cnt FROM media_articles")
    count = cur.fetchone()["cnt"]
    conn.close()

    if count < 10:
        logger.info("Insufficient media data, generating samples...")
        generate_sample_media_data()


def get_national_perception_score(team_id: int, days: int = 30) -> dict:
    """Calculate national perception score for a team."""
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT sentiment_compound, source FROM media_articles
        WHERE team_id = ? AND published_at >= datetime('now', ?)
        ORDER BY published_at DESC
    """, (team_id, f"-{days} days"))

    rows = cur.fetchall()
    conn.close()

    if not rows:
        return {"score": 0, "article_count": 0, "by_source": {}}

    all_scores = [r["sentiment_compound"] for r in rows]
    by_source = {}
    for r in rows:
        src = r["source"]
        if src not in by_source:
            by_source[src] = []
        by_source[src].append(r["sentiment_compound"])

    source_avgs = {src: round(sum(scores) / len(scores), 4) for src, scores in by_source.items()}

    return {
        "score": round(sum(all_scores) / len(all_scores), 4),
        "article_count": len(all_scores),
        "by_source": source_avgs,
    }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    collect_media_sentiment()
