#!/usr/bin/env python3
"""CLI for Big 12 Analyzer — data refresh and management commands."""

import argparse
import logging
import sys

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("manage")


def cmd_init(args):
    """Initialize database and seed teams."""
    from db.models import init_db, seed_teams
    logger.info("Initializing database...")
    init_db()
    seed_teams()
    logger.info("Database initialized and teams seeded.")


def cmd_refresh(args):
    """Refresh all data sources."""
    from db.models import init_db, seed_teams
    from scrapers.sports_reference import scrape_team_stats, scrape_conference_stats
    from scrapers.espn_scraper import scrape_espn_stats
    from sentiment.reddit_sentiment import collect_reddit_sentiment
    from sentiment.media_sentiment import collect_media_sentiment
    from analytics.rankings import compute_power_rankings, save_rankings

    logger.info("=== Starting full data refresh ===")

    init_db()
    seed_teams()

    if not args.skip_scrape:
        logger.info("--- Scraping sports stats ---")
        try:
            scrape_team_stats(args.season)
            scrape_conference_stats(args.season)
        except Exception as e:
            logger.error(f"Sports Reference scraping failed: {e}")

        try:
            scrape_espn_stats(args.season)
        except Exception as e:
            logger.error(f"ESPN scraping failed: {e}")

    logger.info("--- Collecting fan sentiment ---")
    collect_reddit_sentiment()

    logger.info("--- Collecting media sentiment ---")
    collect_media_sentiment()

    logger.info("--- Computing power rankings ---")
    rankings = compute_power_rankings(season=args.season)
    save_rankings(rankings, season=args.season)

    logger.info("=== Data refresh complete ===")
    logger.info(f"Top 5 Power Rankings:")
    for team in rankings[:5]:
        logger.info(f"  #{team['power_rank']} {team['team_name']} "
                     f"({team['wins']}-{team['losses']}) "
                     f"Score: {team['composite_score']:.1f}")


def cmd_rankings(args):
    """Show current power rankings."""
    from db.models import init_db, seed_teams
    init_db()
    seed_teams()

    from analytics.rankings import compute_power_rankings
    rankings = compute_power_rankings(season=args.season)

    print(f"\n{'Rank':<6}{'Team':<20}{'Record':<10}{'Composite':<12}"
          f"{'Stats':<10}{'Fan Sent':<12}{'Natl Sent':<12}")
    print("-" * 82)
    for t in rankings:
        print(f"#{t['power_rank']:<5}{t['team_name']:<20}"
              f"{t['wins']}-{t['losses']:<8}{t['composite_score']:<12.1f}"
              f"{t['stat_score']:<10.1f}{t['fan_sentiment_score']:<12.1f}"
              f"{t['national_sentiment_score']:<12.1f}")


def cmd_seed_sample(args):
    """Generate sample data for development/demo."""
    from db.models import init_db, seed_teams
    from sentiment.reddit_sentiment import _generate_sample_sentiment
    from sentiment.media_sentiment import generate_sample_media_data
    from analytics.rankings import compute_power_rankings, save_rankings
    import random

    init_db()
    seed_teams()

    # Generate sample season stats
    from db.models import get_connection
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id FROM teams")
    teams = cur.fetchall()

    season = args.season or 2025
    for team in teams:
        wins = random.randint(2, 12)
        losses = 12 - wins
        ppg = round(random.uniform(18, 42), 1)
        papg = round(random.uniform(16, 38), 1)
        ypg = round(random.uniform(300, 500), 1)
        yapg = round(random.uniform(280, 450), 1)
        to_margin = round(random.uniform(-1.5, 1.5), 1)
        sos = round(random.uniform(-3, 8), 2)
        sp_plus = round(random.uniform(-5, 20), 1)

        cur.execute("""
            INSERT OR REPLACE INTO season_stats
            (team_id, season, week, wins, losses, points_per_game,
             points_allowed_per_game, yards_per_game, yards_allowed_per_game,
             turnover_margin, strength_of_schedule, sp_plus_rating)
            VALUES (?, ?, 14, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (team["id"], season, wins, losses, ppg, papg, ypg, yapg,
              to_margin, sos, sp_plus))

        # Generate game results
        opponents = ["Team A", "Team B", "Team C", "Team D", "Team E",
                      "Team F", "Team G", "Team H", "Team I", "Team J",
                      "Team K", "Team L"]
        w_count = 0
        for week in range(1, 13):
            is_win = w_count < wins and (random.random() > 0.3 or 12 - week <= wins - w_count)
            t_score = random.randint(14, 52)
            o_score = random.randint(7, 45)
            if is_win:
                t_score = max(t_score, o_score + random.randint(1, 14))
                result = "W"
                w_count += 1
            else:
                o_score = max(o_score, t_score + random.randint(1, 14))
                result = "L"

            cur.execute("""
                INSERT OR REPLACE INTO games
                (season, week, team_id, opponent, is_home, team_score, opponent_score, result)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (season, week, team["id"], opponents[week - 1],
                  random.randint(0, 1), t_score, o_score, result))

    conn.commit()
    conn.close()

    logger.info("Sample season stats and games generated.")

    _generate_sample_sentiment()
    generate_sample_media_data()

    rankings = compute_power_rankings(season=season)
    save_rankings(rankings, season=season)
    logger.info("Sample data generation complete.")

    # Show rankings
    cmd_rankings(args)


def main():
    parser = argparse.ArgumentParser(description="Big 12 Analyzer CLI")
    parser.add_argument("--season", type=int, default=None, help="Season year")
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("init", help="Initialize database")
    refresh_parser = subparsers.add_parser("refresh", help="Refresh all data")
    refresh_parser.add_argument("--skip-scrape", action="store_true",
                                help="Skip web scraping, only update sentiment and rankings")

    subparsers.add_parser("rankings", help="Show power rankings")
    subparsers.add_parser("seed-sample", help="Generate sample data for demo")

    args = parser.parse_args()

    commands = {
        "init": cmd_init,
        "refresh": cmd_refresh,
        "rankings": cmd_rankings,
        "seed-sample": cmd_seed_sample,
    }

    if args.command in commands:
        commands[args.command](args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
