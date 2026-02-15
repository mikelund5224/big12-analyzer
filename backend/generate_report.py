#!/usr/bin/env python3
"""Generate a weekly markdown report for Big 12 football analysis."""

import logging
import sys
from datetime import datetime

from db.models import init_db, seed_teams, get_connection
from analytics.rankings import (
    compute_power_rankings,
    compute_momentum_index,
    compute_sentiment_reality_divergence,
)
from sentiment.reddit_sentiment import get_team_sentiment_scores
from sentiment.media_sentiment import get_national_perception_score

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("report")


def generate_weekly_report(season: int = None) -> str:
    if season is None:
        season = datetime.now().year if datetime.now().month > 7 else datetime.now().year - 1

    init_db()
    seed_teams()

    rankings = compute_power_rankings(season=season)
    today = datetime.now().strftime("%B %d, %Y")

    # Enrich with momentum and divergence
    for team in rankings:
        team["momentum_index"] = compute_momentum_index(team["team_id"], season)
        team["divergence"] = compute_sentiment_reality_divergence(
            team["team_id"],
            team["stat_score"],
            team["fan_sentiment_score"],
            team["national_sentiment_score"],
        )

    lines = []
    lines.append(f"# Big 12 Football Weekly Report")
    lines.append(f"**Generated: {today} | Season: {season}**")
    lines.append("")
    lines.append("---")
    lines.append("")

    # ── Top 5 Power Rankings ──
    lines.append("## Top 5 Power Rankings")
    lines.append("")
    for team in rankings[:5]:
        record = f"{team['wins']}-{team['losses']}"
        momentum_arrow = "↑" if team["momentum_index"] > 10 else ("↓" if team["momentum_index"] < -10 else "→")
        rank_change = ""
        if team["rank_change"] > 0:
            rank_change = f" (↑{team['rank_change']})"
        elif team["rank_change"] < 0:
            rank_change = f" (↓{abs(team['rank_change'])})"

        lines.append(f"### #{team['power_rank']} {team['team_name']} ({record}){rank_change}")
        lines.append(f"- **Composite Score:** {team['composite_score']:.1f}")
        lines.append(f"- **Statistical Score:** {team['stat_score']:.1f} | "
                      f"**Fan Sentiment:** {team['fan_sentiment_score']:.1f} | "
                      f"**National Sentiment:** {team['national_sentiment_score']:.1f}")
        lines.append(f"- **Momentum:** {momentum_arrow} {team['momentum_index']:.1f}")

        # Brief justification
        if team["stat_score"] > 70:
            lines.append(f"- *Elite on-field performance driving their ranking.*")
        elif team["fan_sentiment_score"] > 70:
            lines.append(f"- *Fan enthusiasm is sky-high; stats need to catch up.*")
        elif team["momentum_index"] > 20:
            lines.append(f"- *Trending sharply upward — one of the hottest teams in the conference.*")
        else:
            lines.append(f"- *Balanced profile across stats and sentiment.*")
        lines.append("")

    # ── Biggest Sentiment Shifts ──
    lines.append("---")
    lines.append("")
    lines.append("## Biggest Sentiment Shifts")
    lines.append("")

    sentiment_sorted = sorted(rankings, key=lambda x: abs(x["momentum_index"]), reverse=True)
    for team in sentiment_sorted[:5]:
        direction = "↑ UP" if team["momentum_index"] > 0 else "↓ DOWN"
        lines.append(f"- **{team['team_name']}** — Momentum: {direction} "
                      f"({team['momentum_index']:.1f}) | "
                      f"Fan sentiment: {team['fan_sentiment_score']:.1f}")
    lines.append("")

    # ── Teams Trending Up ──
    lines.append("---")
    lines.append("")
    lines.append("## Teams Trending Up")
    lines.append("")
    trending_up = [t for t in rankings if t["momentum_index"] > 10]
    trending_up.sort(key=lambda x: x["momentum_index"], reverse=True)
    if trending_up:
        for team in trending_up[:5]:
            lines.append(f"- **{team['team_name']}** — Momentum +{team['momentum_index']:.1f}, "
                          f"Record: {team['wins']}-{team['losses']}")
    else:
        lines.append("- No significant upward trends this week.")
    lines.append("")

    # ── Teams Trending Down ──
    lines.append("## Teams Trending Down")
    lines.append("")
    trending_down = [t for t in rankings if t["momentum_index"] < -10]
    trending_down.sort(key=lambda x: x["momentum_index"])
    if trending_down:
        for team in trending_down[:5]:
            lines.append(f"- **{team['team_name']}** — Momentum {team['momentum_index']:.1f}, "
                          f"Record: {team['wins']}-{team['losses']}")
    else:
        lines.append("- No significant downward trends this week.")
    lines.append("")

    # ── Bold Predictions ──
    lines.append("---")
    lines.append("")
    lines.append("## Bold Predictions")
    lines.append("")
    lines.append("*Based on sentiment-stat divergence analysis:*")
    lines.append("")

    overrated = [t for t in rankings if t["divergence"]["divergence_label"] == "overrated"]
    underrated = [t for t in rankings if t["divergence"]["divergence_label"] == "underrated"]

    if underrated:
        most_underrated = max(underrated, key=lambda x: abs(x["divergence"]["divergence"]))
        lines.append(f"- **{most_underrated['team_name']} is being slept on.** "
                      f"Their stats (score: {most_underrated['stat_score']:.1f}) outpace "
                      f"their perception (score: {most_underrated['divergence']['perception_score']:.1f}). "
                      f"Expect a rise in the coming weeks.")

    if overrated:
        most_overrated = max(overrated, key=lambda x: abs(x["divergence"]["divergence"]))
        lines.append(f"- **{most_overrated['team_name']} may be due for a correction.** "
                      f"Perception ({most_overrated['divergence']['perception_score']:.1f}) "
                      f"is running ahead of performance ({most_overrated['stat_score']:.1f}).")

    # Fan vs Media divergence
    fan_media_gap = sorted(rankings,
                            key=lambda x: abs(x["divergence"]["fan_national_gap"]),
                            reverse=True)
    if fan_media_gap:
        top = fan_media_gap[0]
        if top["divergence"]["fan_national_label"] == "fans_higher":
            lines.append(f"- **{top['team_name']}'s fanbase is way more optimistic than national media.** "
                          f"Fan sentiment: {top['fan_sentiment_score']:.1f} vs "
                          f"National: {top['national_sentiment_score']:.1f}. "
                          f"One side will be proven right soon.")
        elif top["divergence"]["fan_national_label"] == "media_higher":
            lines.append(f"- **National media loves {top['team_name']} more than their own fans.** "
                          f"National: {top['national_sentiment_score']:.1f} vs "
                          f"Fan: {top['fan_sentiment_score']:.1f}. "
                          f"The fanbase knows something the pundits don't.")

    lines.append("")
    lines.append("---")
    lines.append("")

    # ── Full Rankings Table ──
    lines.append("## Complete Power Rankings")
    lines.append("")
    lines.append("| Rank | Team | Record | Composite | Stats | Fan Sent | Natl Sent | Momentum |")
    lines.append("|------|------|--------|-----------|-------|----------|-----------|----------|")
    for team in rankings:
        record = f"{team['wins']}-{team['losses']}"
        m_arrow = "↑" if team["momentum_index"] > 10 else ("↓" if team["momentum_index"] < -10 else "→")
        lines.append(f"| {team['power_rank']} | {team['team_name']} | {record} | "
                      f"{team['composite_score']:.1f} | {team['stat_score']:.1f} | "
                      f"{team['fan_sentiment_score']:.1f} | {team['national_sentiment_score']:.1f} | "
                      f"{m_arrow} {team['momentum_index']:.1f} |")

    lines.append("")
    lines.append("---")
    lines.append(f"*Report generated by Big 12 Analyzer on {today}*")
    lines.append("")

    return "\n".join(lines)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Generate Big 12 Weekly Report")
    parser.add_argument("--season", type=int, default=None)
    parser.add_argument("--output", "-o", default=None,
                        help="Output file path (default: stdout)")
    args = parser.parse_args()

    report = generate_weekly_report(args.season)

    if args.output:
        with open(args.output, "w") as f:
            f.write(report)
        logger.info(f"Report written to {args.output}")
    else:
        print(report)
