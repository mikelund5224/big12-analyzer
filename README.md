# Big 12 Football Analyzer

Full-stack analytics platform for Big 12 conference football. Combines on-field statistics, fan sentiment (Reddit), and national media sentiment into composite power rankings, momentum tracking, and sentiment-reality divergence analysis.

## Quick Start

```bash
docker-compose up --build
```

- **Frontend**: http://localhost:3000
- **API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

The app auto-seeds sample data on first run so you get a working dashboard immediately.

## Features

- **Power Rankings** — Composite scores: 60% stats + 20% fan sentiment + 20% national media sentiment (configurable weights)
- **Momentum Index** — Recent performance trends + sentiment trajectory
- **Sentiment-Reality Divergence** — Identifies overrated/underrated teams
- **Matchup Comparison** — Side-by-side team breakdowns with predicted edge
- **Fan vs National Sentiment** — Highlights perception gaps between fanbases and media
- **Weekly Recap** — Biggest movers, sentiment shifts, bold predictions
- **CSV/JSON Export** — Full data export for external analysis
- **Automated Reports** — Markdown weekly reports

## Architecture

```
big12-analyzer/
├── backend/
│   ├── api/              # FastAPI REST endpoints
│   ├── analytics/        # Rankings, momentum, divergence
│   ├── scrapers/         # Sports Reference, ESPN data collection
│   ├── sentiment/        # Reddit (PRAW/VADER) + media sentiment
│   ├── db/               # SQLite models
│   ├── manage.py         # CLI (init, refresh, seed-sample, rankings)
│   └── generate_report.py
├── frontend/             # React 18 + Tailwind + Recharts
├── docker-compose.yml
└── README.md
```

## Backend CLI

```bash
cd backend

# Initialize database
python manage.py init

# Generate sample data (for demo/development)
python manage.py seed-sample --season 2025

# Full data refresh (scrape + sentiment + rankings)
python manage.py refresh --season 2025

# Skip scraping, just update sentiment and rankings
python manage.py refresh --skip-scrape

# Show current power rankings
python manage.py rankings

# Generate weekly markdown report
python generate_report.py --season 2025 -o report.md
```

## API Endpoints

| Endpoint | Description |
|---|---|
| `GET /api/teams` | All Big 12 teams |
| `GET /api/teams/{id}` | Team detail with stats and sentiment |
| `GET /api/rankings` | Power rankings (configurable weights via query params) |
| `GET /api/momentum/{id}` | Team momentum index |
| `GET /api/divergence` | Sentiment-reality divergence for all teams |
| `GET /api/matchup/{id1}/{id2}` | Head-to-head comparison |
| `GET /api/weekly-changes` | Week-over-week deltas |
| `GET /api/sentiment/{id}/posts` | Reddit posts with sentiment |
| `GET /api/sentiment/{id}/media` | Media articles with sentiment |
| `GET /api/sentiment/{id}/trend` | Sentiment trend over time |
| `GET /api/sentiment/fan-vs-national` | Fan vs national sentiment comparison |
| `GET /api/export/json` | Full JSON export |
| `GET /api/export/csv` | CSV download |

## Live Data

To pull real data, set these environment variables:

```bash
# Reddit API (for fan sentiment)
export REDDIT_CLIENT_ID=your_client_id
export REDDIT_CLIENT_SECRET=your_client_secret

# Then run refresh
python manage.py refresh
```

Without Reddit credentials, the app generates realistic sample data.

## Weekly Report Cron

```bash
# Run every Monday at 6 AM
0 6 * * 1 cd /path/to/big12-analyzer/backend && python generate_report.py -o /path/to/reports/week_$(date +\%Y\%m\%d).md
```

## Tech Stack

- **Backend**: Python 3.11, FastAPI, SQLite, PRAW, VADER Sentiment, BeautifulSoup
- **Frontend**: React 18, Vite, Tailwind CSS, Recharts, React Router
- **Infra**: Docker Compose
