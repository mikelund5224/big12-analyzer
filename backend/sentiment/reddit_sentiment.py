"""Reddit sentiment analysis using PRAW + VADER."""

import logging
import os
from datetime import datetime
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

from db.models import get_connection, BIG12_TEAMS

logger = logging.getLogger(__name__)
analyzer = SentimentIntensityAnalyzer()

REDDIT_CLIENT_ID = os.environ.get("REDDIT_CLIENT_ID", "")
REDDIT_CLIENT_SECRET = os.environ.get("REDDIT_CLIENT_SECRET", "")
REDDIT_USER_AGENT = os.environ.get("REDDIT_USER_AGENT", "Big12Analyzer/1.0")


def _label_sentiment(compound: float) -> str:
    if compound >= 0.05:
        return "positive"
    elif compound <= -0.05:
        return "negative"
    return "neutral"


def _analyze_text(text: str) -> dict:
    scores = analyzer.polarity_scores(text)
    return {
        "compound": scores["compound"],
        "pos": scores["pos"],
        "neg": scores["neg"],
        "neu": scores["neu"],
        "label": _label_sentiment(scores["compound"]),
    }


def collect_reddit_sentiment():
    """Collect posts from r/CFB and team subreddits, run VADER sentiment."""
    try:
        import praw
    except ImportError:
        logger.error("PRAW not installed. Install with: pip install praw")
        return

    if not REDDIT_CLIENT_ID or not REDDIT_CLIENT_SECRET:
        logger.warning("Reddit API credentials not set. Set REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET env vars.")
        logger.info("Generating sample sentiment data instead...")
        _generate_sample_sentiment()
        return

    reddit = praw.Reddit(
        client_id=REDDIT_CLIENT_ID,
        client_secret=REDDIT_CLIENT_SECRET,
        user_agent=REDDIT_USER_AGENT,
    )

    conn = get_connection()
    cur = conn.cursor()

    # Get team IDs
    cur.execute("SELECT id, name, subreddit FROM teams")
    teams = {row["name"]: {"id": row["id"], "subreddit": row["subreddit"]} for row in cur.fetchall()}

    # Scrape r/CFB
    logger.info("Scraping r/CFB...")
    try:
        for post in reddit.subreddit("CFB").hot(limit=100):
            title_lower = post.title.lower()
            for team_name, team_data in teams.items():
                if team_name.lower() in title_lower:
                    text = f"{post.title} {post.selftext or ''}"
                    sentiment = _analyze_text(text)
                    cur.execute("""
                        INSERT OR IGNORE INTO sentiment_posts
                        (team_id, source, subreddit, post_id, title, body, author, score,
                         sentiment_compound, sentiment_pos, sentiment_neg, sentiment_neu,
                         sentiment_label, posted_at)
                        VALUES (?, 'reddit', 'CFB', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (team_data["id"], post.id, post.title,
                          (post.selftext or "")[:500], str(post.author), post.score,
                          sentiment["compound"], sentiment["pos"],
                          sentiment["neg"], sentiment["neu"],
                          sentiment["label"],
                          datetime.fromtimestamp(post.created_utc).isoformat()))
    except Exception as e:
        logger.error(f"Error scraping r/CFB: {e}")

    # Scrape each team's subreddit
    for team_name, team_data in teams.items():
        sub = team_data["subreddit"]
        if not sub:
            continue
        logger.info(f"Scraping r/{sub}...")
        try:
            for post in reddit.subreddit(sub).hot(limit=50):
                text = f"{post.title} {post.selftext or ''}"
                sentiment = _analyze_text(text)
                cur.execute("""
                    INSERT OR IGNORE INTO sentiment_posts
                    (team_id, source, subreddit, post_id, title, body, author, score,
                     sentiment_compound, sentiment_pos, sentiment_neg, sentiment_neu,
                     sentiment_label, posted_at)
                    VALUES (?, 'reddit', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (team_data["id"], sub, post.id, post.title,
                      (post.selftext or "")[:500], str(post.author), post.score,
                      sentiment["compound"], sentiment["pos"],
                      sentiment["neg"], sentiment["neu"],
                      sentiment["label"],
                      datetime.fromtimestamp(post.created_utc).isoformat()))
        except Exception as e:
            logger.error(f"Error scraping r/{sub}: {e}")

    conn.commit()
    conn.close()
    logger.info("Reddit sentiment collection complete.")


def _generate_sample_sentiment():
    """Generate realistic sample sentiment data when Reddit API is unavailable."""
    import random
    from datetime import timedelta

    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, name FROM teams")
    teams = cur.fetchall()

    now = datetime.now()
    sample_titles = [
        "{team} looking strong this season",
        "Disappointed in {team}'s performance",
        "{team} has real playoff potential",
        "What happened to {team}?",
        "{team} coach is doing a great job",
        "Hot take: {team} is overrated",
        "{team} recruiting class is fire",
        "{team} defense needs work",
        "Bold prediction: {team} wins the Big 12",
        "{team} is building something special",
        "Can {team} bounce back?",
        "{team} just keeps getting better",
        "Worried about {team}'s schedule",
        "{team} fans are the best in the Big 12",
        "{team}'s offense is elite this year",
    ]

    for team in teams:
        team_id, team_name = team["id"], team["name"]
        # Generate 30 posts over last 30 days
        for i in range(30):
            days_ago = random.randint(0, 30)
            posted_at = (now - timedelta(days=days_ago)).isoformat()
            title_template = random.choice(sample_titles)
            title = title_template.format(team=team_name)
            sentiment = _analyze_text(title)

            cur.execute("""
                INSERT OR IGNORE INTO sentiment_posts
                (team_id, source, subreddit, post_id, title, body, author, score,
                 sentiment_compound, sentiment_pos, sentiment_neg, sentiment_neu,
                 sentiment_label, posted_at)
                VALUES (?, 'reddit', 'CFB', ?, ?, '', 'sample_user', ?, ?, ?, ?, ?, ?, ?)
            """, (team_id, f"sample_{team_id}_{i}", title,
                  random.randint(1, 500),
                  sentiment["compound"], sentiment["pos"],
                  sentiment["neg"], sentiment["neu"],
                  sentiment["label"], posted_at))

    conn.commit()
    conn.close()
    logger.info("Sample Reddit sentiment data generated.")


def get_team_sentiment_scores(team_id: int, days: int = 30) -> dict:
    """Calculate rolling sentiment scores for a team."""
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT sentiment_compound, posted_at FROM sentiment_posts
        WHERE team_id = ? AND source = 'reddit'
        AND posted_at >= datetime('now', ?)
        ORDER BY posted_at DESC
    """, (team_id, f"-{days} days"))

    rows = cur.fetchall()
    conn.close()

    if not rows:
        return {"avg_7d": 0, "avg_30d": 0, "total_posts": 0, "positive_pct": 0}

    all_scores = [r["sentiment_compound"] for r in rows]
    recent_7d = [r["sentiment_compound"] for r in rows
                 if r["posted_at"] and r["posted_at"] >= (datetime.now().isoformat()[:10])]

    avg_30d = sum(all_scores) / len(all_scores) if all_scores else 0
    avg_7d = sum(recent_7d) / len(recent_7d) if recent_7d else avg_30d
    positive_pct = len([s for s in all_scores if s >= 0.05]) / len(all_scores) * 100

    return {
        "avg_7d": round(avg_7d, 4),
        "avg_30d": round(avg_30d, 4),
        "total_posts": len(all_scores),
        "positive_pct": round(positive_pct, 1),
    }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    collect_reddit_sentiment()
