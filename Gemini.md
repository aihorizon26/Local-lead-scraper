# 🤖 Local Business Lead Scraper Agent
### Specification & Operational Guide — v1.0

---

## Table of Contents
1. [Overview](#overview)
2. [Agent Philosophy](#agent-philosophy)
3. [Configuration](#configuration)
4. [Architecture](#architecture)
5. [Memory System](#memory-system)
6. [Scraping Pipeline](#scraping-pipeline)
7. [Lead Qualification](#lead-qualification)
8. [WhatsApp Verification](#whatsapp-verification)
9. [Social Media Detection](#social-media-detection)
10. [Lead Scoring System](#lead-scoring-system)
11. [Output & Delivery](#output--delivery)
12. [Scheduling](#scheduling)
13. [Learning & Adaptation](#learning--adaptation)
14. [Re-scrape Rules](#re-scrape-rules)
15. [Tech Stack & Dependencies](#tech-stack--dependencies)
16. [File Structure](#file-structure)
17. [Error Handling](#error-handling)
18. [Setup Guide](#setup-guide)
19. [Example Run](#example-run)
20. [Roadmap](#roadmap)

---

## Overview

This agent is a scheduled, intelligent local business lead scraper. It targets businesses listed on **Google Maps** that meet all of the following criteria:

- Listed under a **specified niche** (e.g., barbershops, dentists, restaurants)
- Located in a **specified city/region**
- Have **good reviews** (≥4.0 stars, ≥10 reviews)
- Have **NO website** listed on their Google profile
- Have a **phone number** listed on their Google profile
- Ideally have their phone **registered on WhatsApp**
- Optionally have **Instagram or TikTok** social media presence

The agent runs **every morning on a schedule**, collects up to **50 qualified leads per run**, avoids duplicates via persistent memory, scores and ranks each lead, and exports results to a **CSV file** per niche/location combination.

---

## Agent Philosophy

> This agent is built to **learn as it goes**. Every run makes it smarter — it remembers what it has seen, adapts its behavior based on patterns, avoids redundant work, and improves lead quality over time.

Core principles:

- **Never scrape the same business twice** unless the re-scrape window has passed
- **Prioritize quality over quantity** — 50 strong leads beat 200 weak ones
- **Score everything** — every lead gets a numerical score so you always know the hottest prospects
- **Fail gracefully** — if one step fails, log it and move on, never crash the full pipeline
- **Be transparent** — every decision the agent makes is logged with a reason

---

## Configuration

All agent settings are controlled via a single config file: `config.yaml`

```yaml
# ──────────────────────────────────────────────
# AGENT CONFIGURATION FILE
# ──────────────────────────────────────────────

run:
  leads_per_run: 50
  schedule_time: "07:00"          # 24hr format, local time
  schedule_timezone: "Africa/Lagos"  # Change to your timezone

target:
  niche: "barbershops"            # Change per campaign e.g. "dentists", "salons"
  location: "Lagos, Nigeria"      # Change per campaign e.g. "Accra, Ghana"
  search_radius_km: 20            # How wide to cast the net

filters:
  min_rating: 4.0
  min_review_count: 10
  require_phone: true
  exclude_if_has_website: true     # Skip if ANY website is listed (even Facebook link)

scoring:
  whatsapp_verified: 30           # Points for WhatsApp confirmed
  has_instagram: 20               # Points for Instagram found
  has_tiktok: 10                  # Points for TikTok found
  review_count_weight: 0.5        # Points per review (e.g. 40 reviews = 20 pts)
  rating_weight: 10               # Points per star above 4.0 (e.g. 4.5 = 5 pts)

memory:
  scope: "per_niche_location"     # Options: per_niche_location | global
  rescrape_after_days: 90         # Re-qualify a lead after this many days

output:
  format: "csv"                   # Options: csv | notion (csv is default)
  output_dir: "./output"
  notion_integration_token: ""    # Optional: fill in if using Notion
  notion_database_id: ""          # Optional: fill in if using Notion

logging:
  level: "INFO"                   # Options: DEBUG | INFO | WARNING | ERROR
  log_dir: "./logs"
```

> ⚠️ **To switch campaigns**, just change `niche` and `location` in the config. The memory system will automatically create a new memory file for each unique niche + location combination.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        AGENT RUNNER                              │
│                   (runs daily at 07:00)                          │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                    CONFIG LOADER                                  │
│         Reads config.yaml → sets niche, location, filters        │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                    MEMORY MANAGER                                 │
│   Loads memory file for this niche+location combination          │
│   Checks which businesses have already been scraped              │
│   Flags businesses eligible for re-scrape (90+ days old)         │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                   GOOGLE MAPS SCRAPER                             │
│   Searches Maps for niche + location                              │
│   Extracts: name, address, phone, rating, review count,          │
│   website field, category, hours, Maps URL                        │
│   Skips businesses already in memory                             │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                  LEAD QUALIFIER                                    │
│   Applies filters: rating ≥ 4.0, reviews ≥ 10,                   │
│   has phone, no website listed                                    │
│   Discards leads that don't pass all filters                     │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                 WHATSAPP CHECKER                                   │
│   Uses wa.me unofficial method to test if number                  │
│   is registered on WhatsApp                                       │
│   Marks each lead: whatsapp_status = confirmed | unconfirmed     │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│               SOCIAL MEDIA DETECTOR                               │
│   Searches Instagram and TikTok for business name + location     │
│   Attempts to find matching handles                               │
│   Marks each lead with found handles or null                     │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                   LEAD SCORER                                     │
│   Calculates score for each lead based on scoring weights         │
│   Sorts leads highest → lowest score                              │
│   Selects top 50 for this run                                    │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                  OUTPUT WRITER                                     │
│   Writes leads to CSV (or Notion if configured)                   │
│   Updates memory file with newly scraped businesses               │
│   Writes run summary to log                                       │
└─────────────────────────────────────────────────────────────────┘
```

---

## Memory System

The memory system is the agent's **brain**. It ensures the agent never wastes time on businesses it has already processed and learns from every run.

### Memory File Location

```
./memory/
  └── {niche}_{location_slug}.json
  
# Examples:
# barbershops_lagos_nigeria.json
# dentists_accra_ghana.json
# salons_nairobi_kenya.json
```

Each file is **automatically created** on first run for that niche + location.

### Memory File Structure

```json
{
  "meta": {
    "niche": "barbershops",
    "location": "Lagos, Nigeria",
    "created_at": "2025-01-01T07:00:00Z",
    "last_run": "2025-03-17T07:00:00Z",
    "total_runs": 45,
    "total_leads_collected": 312,
    "total_businesses_seen": 890
  },
  "scraped_businesses": {
    "ChIJxxxxxxxxxxxxxxx": {
      "name": "Kings Barbershop",
      "phone": "+2348012345678",
      "address": "14 Allen Avenue, Ikeja",
      "first_scraped": "2025-01-10T07:00:00Z",
      "last_scraped": "2025-01-10T07:00:00Z",
      "qualified": true,
      "score": 78,
      "whatsapp": "confirmed",
      "instagram": "@kingsbarbershoplag",
      "tiktok": null,
      "rescrape_due": "2025-04-10T07:00:00Z",
      "exported": true
    }
  },
  "disqualified_businesses": {
    "ChIJyyyyyyyyyyyyyyy": {
      "name": "Cuts & More",
      "reason": "has_website",
      "checked_at": "2025-01-11T07:00:00Z"
    }
  },
  "learning": {
    "avg_score_per_run": [65, 70, 72, 75],
    "whatsapp_hit_rate": 0.68,
    "instagram_hit_rate": 0.41,
    "tiktok_hit_rate": 0.12,
    "common_disqualify_reasons": {
      "has_website": 234,
      "low_rating": 89,
      "no_phone": 156,
      "low_reviews": 44
    }
  }
}
```

### How Memory Works

| Situation | Agent Behavior |
|-----------|---------------|
| Business seen before (< 90 days) | Skip entirely, don't re-check |
| Business seen before (≥ 90 days) | Re-scrape and re-qualify |
| Business disqualified before | Skip unless re-scrape window passed |
| New business never seen | Full pipeline processing |
| Business now has a website | Disqualify and log reason |

---

## Scraping Pipeline

### Step 1 — Google Maps Search

The agent constructs a search query and scrapes Google Maps results.

**Search query format:**
```
"{niche}" near "{location}"
```

**Examples:**
```
"barbershops" near "Lagos, Nigeria"
"dentists" near "Accra, Ghana"
"nail salons" near "Nairobi, Kenya"
```

**Scraping method:**

The agent uses **Playwright** (headless Chromium) to:

1. Open `https://www.google.com/maps/search/{query}`
2. Scroll the results panel to load more listings (up to 120 results per search to find 50 qualified ones)
3. For each listing, click through to the business profile
4. Extract all available data points

**Data extracted per business:**

| Field | Source | Notes |
|-------|--------|-------|
| `place_id` | Maps URL | Used as unique identifier |
| `name` | Profile title | Business name |
| `category` | Profile subtitle | e.g., "Barber shop" |
| `address` | Profile address field | Full street address |
| `phone` | Profile phone field | Raw number as displayed |
| `phone_normalized` | Processed | E.164 format e.g. +2348012345678 |
| `rating` | Star display | Float e.g. 4.3 |
| `review_count` | Review count | Integer |
| `website` | Profile website field | null if none listed |
| `hours` | Hours section | Opening hours if available |
| `maps_url` | Current URL | Direct Google Maps link |
| `scraped_at` | System time | ISO 8601 timestamp |

### Step 2 — Phone Number Normalization

Raw phone numbers from Google Maps can be inconsistently formatted. The agent normalizes all numbers to **E.164 international format** using the `phonenumbers` Python library.

```python
# Examples of normalization:
"0801 234 5678"     → "+2348012345678"   (Nigeria detected from location)
"(0)20 7946 0958"   → "+442079460958"    (UK detected from location)
"055-123-4567"      → "+233551234567"    (Ghana detected from location)
```

This normalized number is what gets used for WhatsApp checking and is stored in the output.

---

## Lead Qualification

Every scraped business must pass **all four filters** to proceed. A single failure disqualifies the lead.

```
FILTER 1: Rating ≥ 4.0 stars
  ✅ Pass → continue
  ❌ Fail → disqualify, log reason "low_rating", skip

FILTER 2: Review count ≥ 10
  ✅ Pass → continue
  ❌ Fail → disqualify, log reason "low_reviews", skip

FILTER 3: Phone number present
  ✅ Pass → continue
  ❌ Fail → disqualify, log reason "no_phone", skip

FILTER 4: No website listed
  ✅ Pass → continue
  ❌ Fail → disqualify, log reason "has_website", skip
  
  ⚠️ NOTE: ANY link in the website field causes disqualification.
  This includes Facebook.com, Instagram.com, Linktree links, etc.
  If they've listed any URL, they are excluded from leads.
```

Disqualified businesses are saved to memory with their reason so they are never re-processed until the 90-day re-scrape window.

---

## WhatsApp Verification

The agent uses an **unofficial, non-API method** to check if a phone number is active on WhatsApp. This requires no API key or paid account.

### Method: wa.me Link + Playwright

```python
# The agent opens a headless browser and navigates to:
url = f"https://wa.me/{normalized_phone}"

# WhatsApp's response varies:
# ✅ CONFIRMED  → Page shows "Continue to Chat" button — number is on WhatsApp
# ❌ UNCONFIRMED → Page shows error or redirect — number is NOT on WhatsApp
# ⚠️ UNKNOWN    → Page timed out or gave ambiguous response
```

**Important behaviors:**
- Agent waits up to **8 seconds** for the page to resolve before marking as UNKNOWN
- A **random delay of 3–7 seconds** is added between checks to avoid rate limiting
- If more than **10 consecutive UNKNOWN** results occur, the agent pauses for 5 minutes before retrying (anti-ban protection)
- Results are cached in memory — the same number is never checked twice unless the re-scrape window has passed

### WhatsApp Status Values

| Status | Meaning | Score Impact |
|--------|---------|-------------|
| `confirmed` | Number is active on WhatsApp | +30 points |
| `unconfirmed` | Number is NOT on WhatsApp | +0 points |
| `unknown` | Could not determine | +0 points |

---

## Social Media Detection

### Instagram Detection

The agent searches for the business on Instagram using a **Google dorking** approach — no Instagram API required.

```python
# Search query used:
query = f'site:instagram.com "{business_name}" "{city}"'

# If results return an instagram.com/... URL:
# → Extract the handle from the URL
# → Store as instagram_handle

# If no results:
# → Mark instagram_handle as null
```

**Confidence scoring for Instagram:**

The agent applies confidence logic before accepting a match:

| Condition | Confidence |
|-----------|-----------|
| Business name + city both appear in URL or bio | HIGH — accept |
| Business name appears but city does not | MEDIUM — accept with flag |
| Only partial name match | LOW — discard |

Only HIGH and MEDIUM confidence matches are stored. LOW confidence matches are discarded and logged.

### TikTok Detection

Same Google dorking approach:

```python
query = f'site:tiktok.com "{business_name}" "{city}"'
```

Same confidence rules apply.

### Social Media Notes

- Social media detection is **best-effort** — a null result does not disqualify a lead
- The agent logs the search query used so you can manually verify if needed
- False positives are possible (different business with same name) — review handles before outreach
- Over time, the agent tracks its **hit rate** per niche/location in the learning section of memory, so you know how likely social media detection is to succeed for your specific market

---

## Lead Scoring System

Every qualified lead gets a **score out of 100** (can exceed 100 with bonuses).

### Scoring Formula

```
SCORE = whatsapp_points
      + instagram_points
      + tiktok_points
      + review_count_points
      + rating_points
      + bonus_points
```

### Points Breakdown

| Factor | Condition | Points |
|--------|-----------|--------|
| WhatsApp | `confirmed` | **+30** |
| WhatsApp | `unconfirmed` or `unknown` | +0 |
| Instagram | Handle found (HIGH confidence) | **+20** |
| Instagram | Handle found (MEDIUM confidence) | +10 |
| Instagram | Not found | +0 |
| TikTok | Handle found | **+10** |
| TikTok | Not found | +0 |
| Review count | Per review × 0.5 (capped at 25 pts) | up to **+25** |
| Rating | (rating - 4.0) × 10 | up to **+10** |
| **Bonus: Phone format** | Clean local number (not toll-free) | **+5** |

### Scoring Examples

```
Business A: Kings Barbershop
  ✅ WhatsApp confirmed        → +30
  ✅ Instagram found (HIGH)    → +20
  ❌ TikTok not found          → +0
  📊 52 reviews × 0.5 = 26    → +25 (capped)
  ⭐ Rating 4.6 → (0.6 × 10)  → +6
  📞 Clean local number        → +5
  ─────────────────────────────────
  TOTAL SCORE: 86 🔥 HOT LEAD

Business B: Style Studio
  ❌ WhatsApp unconfirmed      → +0
  ✅ Instagram found (MEDIUM)  → +10
  ❌ TikTok not found          → +0
  📊 14 reviews × 0.5 = 7     → +7
  ⭐ Rating 4.1 → (0.1 × 10)  → +1
  📞 Clean local number        → +5
  ─────────────────────────────────
  TOTAL SCORE: 23 — Warm Lead
```

### Score Tiers

| Score | Tier | Label |
|-------|------|-------|
| 70–100+ | 🔥 | Hot Lead |
| 40–69 | 🌡️ | Warm Lead |
| 10–39 | 🧊 | Cold Lead |
| 0–9 | ⬇️ | Weak Lead |

The output CSV is **always sorted** Hot → Cold so your best leads are at the top.

---

## Output & Delivery

### CSV Output

A new CSV file is created (or appended to) for each run. Files are organized by niche and location.

**File naming convention:**
```
./output/{niche}_{location_slug}_{YYYY-MM-DD}.csv

# Examples:
./output/barbershops_lagos_nigeria_2025-03-17.csv
./output/dentists_accra_ghana_2025-03-18.csv
```

### CSV Column Schema

| Column | Type | Description |
|--------|------|-------------|
| `score` | Integer | Lead score (sorted descending) |
| `score_tier` | String | 🔥 Hot / 🌡️ Warm / 🧊 Cold |
| `business_name` | String | Full business name |
| `category` | String | Business category from Google |
| `phone_raw` | String | Phone as shown on Google |
| `phone_e164` | String | Normalized international format |
| `whatsapp_status` | String | confirmed / unconfirmed / unknown |
| `rating` | Float | Google star rating |
| `review_count` | Integer | Total number of reviews |
| `address` | String | Full street address |
| `city` | String | City extracted from address |
| `instagram_handle` | String | @handle or null |
| `instagram_confidence` | String | HIGH / MEDIUM / null |
| `tiktok_handle` | String | @handle or null |
| `maps_url` | String | Direct Google Maps link |
| `place_id` | String | Google Place ID (unique) |
| `hours` | String | Business hours if available |
| `scraped_at` | DateTime | ISO 8601 timestamp |
| `run_id` | String | Unique identifier for this run |

### Sample CSV Row

```
score,score_tier,business_name,phone_raw,phone_e164,whatsapp_status,rating,review_count,...
86,🔥 Hot,Kings Barbershop,0801 234 5678,+2348012345678,confirmed,4.6,52,...
```

### Notion Integration (Optional)

To use Notion instead of (or alongside) CSV:

1. Create a Notion database with matching column names
2. Generate a Notion Integration Token at [notion.so/my-integrations](https://notion.so/my-integrations)
3. Share your database with the integration
4. Fill in `notion_integration_token` and `notion_database_id` in `config.yaml`

Each lead will be added as a new Notion page with all fields mapped as database properties.

---

## Scheduling

The agent uses **APScheduler** (Python) to run itself every morning.

```python
# Scheduler config in scheduler.py
from apscheduler.schedulers.blocking import BlockingScheduler

scheduler = BlockingScheduler(timezone="Africa/Lagos")

@scheduler.scheduled_job('cron', hour=7, minute=0)
def run_daily_scrape():
    agent.run()

scheduler.start()
```

**To change the time or timezone**, edit `config.yaml`:
```yaml
run:
  schedule_time: "07:00"
  schedule_timezone: "Africa/Lagos"
```

**To run manually at any time:**
```bash
python run_agent.py --manual
```

**Scheduler behavior:**
- If the agent is running when the next schedule fires, it skips that run and logs a warning
- If the machine was off at the scheduled time, it **does not** catch up — it waits for the next scheduled time
- Each run gets a unique `run_id` (timestamp-based) for traceability

---

## Learning & Adaptation

The agent tracks its own performance over time and uses this data to improve.

### What It Tracks

Every run, the following learning metrics are updated in the memory file:

```json
"learning": {
  "avg_score_per_run": [65, 70, 72, 75, 78],
  "whatsapp_hit_rate": 0.68,
  "instagram_hit_rate": 0.41,
  "tiktok_hit_rate": 0.12,
  "avg_leads_per_run": 47.3,
  "disqualification_rates": {
    "has_website": 0.42,
    "low_rating": 0.18,
    "no_phone": 0.28,
    "low_reviews": 0.12
  },
  "score_distribution": {
    "hot": 0.31,
    "warm": 0.44,
    "cold": 0.25
  },
  "search_exhaustion_flag": false,
  "total_leads_lifetime": 1240
}
```

### Adaptive Behaviors

| Trigger | Agent Response |
|---------|---------------|
| `search_exhaustion_flag = true` (< 20 new businesses in last 3 runs) | Logs warning: "This niche/location may be saturated. Consider changing search radius or location." |
| WhatsApp hit rate drops below 30% | Logs insight: "Low WhatsApp adoption in this market — adjust outreach strategy." |
| Instagram hit rate above 60% | Logs insight: "High Instagram presence — prioritize social media outreach for this niche." |
| avg_score trending downward 3 runs in a row | Logs warning: "Lead quality declining — consider expanding search radius or refining niche keyword." |

### Learning Log

A human-readable learning summary is appended to the run log after each run:

```
[2025-03-17 07:04:23] 📊 LEARNING SUMMARY
  → This run: 50 leads collected, avg score: 61
  → WhatsApp hit rate this run: 64% (lifetime avg: 68%)
  → Instagram found: 38% this run
  → Top disqualification reason: has_website (44%)
  → Lead quality trend: STABLE (last 5 runs avg: 63)
  → 847 total businesses seen in this niche/location
  → Estimated remaining unique businesses: ~200
```

---

## Re-scrape Rules

Businesses are re-evaluated after **90 days** by default (configurable).

### Re-scrape Logic

```
On each run, before scraping new businesses:
  
  1. Check memory for businesses where rescrape_due ≤ today
  2. For each eligible business:
     a. Re-fetch their Google Maps profile
     b. Check if they now have a website → if yes, move to disqualified
     c. Check if phone changed
     d. Re-run WhatsApp check (number status may have changed)
     e. Re-run social media detection
     f. Recalculate score
     g. Update memory with new data and new rescrape_due date
  3. If re-scrape yields a still-qualified lead, include it in the output
     CSV marked with rescrape: true column
```

### Why Re-scrape?

- Businesses that had no WhatsApp 3 months ago may have set one up
- Businesses may have closed (rating may have dropped)
- They might have finally launched a website (disqualifying them)
- Social media accounts may have been created
- Review counts increase over time, affecting score

---

## Tech Stack & Dependencies

### Core Language
- **Python 3.11+**

### Libraries

| Library | Purpose | Install |
|---------|---------|---------|
| `playwright` | Headless browser for Google Maps & WhatsApp checks | `pip install playwright` |
| `apscheduler` | Daily scheduling | `pip install apscheduler` |
| `phonenumbers` | Phone normalization to E.164 | `pip install phonenumbers` |
| `pyyaml` | Config file parsing | `pip install pyyaml` |
| `pandas` | CSV generation and manipulation | `pip install pandas` |
| `requests` | HTTP requests for social media dorking | `pip install requests` |
| `beautifulsoup4` | HTML parsing from search results | `pip install beautifulsoup4` |
| `notion-client` | Optional Notion integration | `pip install notion-client` |
| `loguru` | Enhanced logging | `pip install loguru` |
| `tenacity` | Retry logic with backoff | `pip install tenacity` |
| `fake-useragent` | Rotate user agents to avoid detection | `pip install fake-useragent` |

### Install all at once:
```bash
pip install playwright apscheduler phonenumbers pyyaml pandas requests \
            beautifulsoup4 notion-client loguru tenacity fake-useragent

playwright install chromium
```

---

## File Structure

```
local-lead-scraper/
│
├── config.yaml                   # ← Main configuration file (edit this)
│
├── run_agent.py                  # ← Entry point — run this to start agent
├── scheduler.py                  # Daily scheduler
│
├── agent/
│   ├── __init__.py
│   ├── core.py                   # Main agent orchestrator
│   ├── scraper.py                # Google Maps scraping logic
│   ├── qualifier.py              # Lead filtering logic
│   ├── whatsapp_checker.py       # WhatsApp verification
│   ├── social_detector.py        # Instagram / TikTok detection
│   ├── scorer.py                 # Lead scoring engine
│   └── output_writer.py          # CSV and Notion output
│
├── memory/
│   ├── barbershops_lagos_nigeria.json
│   ├── dentists_accra_ghana.json
│   └── ...                       # Auto-created per niche/location
│
├── output/
│   ├── barbershops_lagos_nigeria_2025-03-17.csv
│   └── ...                       # Auto-created per run
│
├── logs/
│   ├── agent_2025-03-17.log      # Detailed run log
│   └── ...                       # One log file per day
│
├── requirements.txt              # All Python dependencies
└── README.md                     # Quick start guide
```

---

## Error Handling

The agent is designed to **never crash a full run** due to a single failure.

### Error Strategy

| Error Type | Behavior |
|-----------|---------|
| Google Maps page fails to load | Skip listing, log error, continue |
| Phone number fails to normalize | Store raw number, mark normalization as failed, continue |
| WhatsApp check times out | Mark status as `unknown`, continue |
| Social media search returns error | Mark handle as null, log error, continue |
| Memory file corrupted | Backup corrupted file, create fresh memory, log critical warning |
| CSV write fails | Retry 3 times with backoff, then write to fallback location |
| Notion API error | Log error, still write CSV as fallback |
| Rate limit detected (429 response) | Pause for 15 minutes, then retry |
| Captcha detected on Google Maps | Log warning, stop run, alert user to check logs |

### Anti-Detection Measures

To avoid being blocked by Google Maps:

- **Randomized delays** between actions (2–6 seconds)
- **Randomized user-agent** rotation via `fake-useragent`
- **Human-like scroll behavior** when loading more results
- **Session rotation** — fresh browser context every 25 listings
- **Max 120 listings per run** — doesn't over-scrape in one session
- If a CAPTCHA is detected, the run stops cleanly and logs an alert

---

## Setup Guide

### 1. Clone / Download the project

```bash
git clone https://github.com/yourrepo/local-lead-scraper
cd local-lead-scraper
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
playwright install chromium
```

### 3. Configure your first campaign

Edit `config.yaml`:

```yaml
target:
  niche: "barbershops"
  location: "Lagos, Nigeria"
```

### 4. Run manually to test

```bash
python run_agent.py --manual
```

Check `./output/` for your CSV and `./logs/` for the run log.

### 5. Start the daily scheduler

```bash
python run_agent.py
```

Leave this running (or set it up as a background service / cron job on your server).

### 6. Switching to a new niche or location

Just update `config.yaml`:

```yaml
target:
  niche: "dentists"
  location: "Accra, Ghana"
```

A new memory file will be automatically created and the agent starts fresh for that combination.

---

## Example Run

```
[2025-03-17 07:00:00] ▶ Starting run RUN_20250317_070000
[2025-03-17 07:00:00] 📋 Config: niche=barbershops | location=Lagos, Nigeria
[2025-03-17 07:00:01] 🧠 Memory loaded: 234 businesses seen, 89 qualified leads to date
[2025-03-17 07:00:01] 🔍 Searching Google Maps: "barbershops" near "Lagos, Nigeria"
[2025-03-17 07:00:08] 📜 Found 112 listings — checking against memory...
[2025-03-17 07:00:08] ⏭ Skipping 67 businesses (already in memory, not due for re-scrape)
[2025-03-17 07:00:08] 🆕 45 new businesses to process
[2025-03-17 07:00:08] ♻ 4 businesses due for re-scrape

[2025-03-17 07:00:09] ─── Processing: Kings Barbershop
[2025-03-17 07:00:11]   ✅ Rating: 4.6 (≥4.0)
[2025-03-17 07:00:11]   ✅ Reviews: 52 (≥10)
[2025-03-17 07:00:11]   ✅ Phone: +2348012345678
[2025-03-17 07:00:11]   ✅ No website listed
[2025-03-17 07:00:15]   📱 WhatsApp: confirmed ✅
[2025-03-17 07:00:18]   📸 Instagram: @kingsbarbershoplag (HIGH confidence) ✅
[2025-03-17 07:00:21]   🎵 TikTok: null
[2025-03-17 07:00:21]   🏆 Score: 86 — 🔥 HOT LEAD

[2025-03-17 07:02:44] ─── Processing: Cuts & More
[2025-03-17 07:02:46]   ❌ DISQUALIFIED — has_website (facebook.com/cutsandmore)

...

[2025-03-17 07:04:19] ✅ 50 qualified leads collected
[2025-03-17 07:04:20] 💾 CSV written: ./output/barbershops_lagos_nigeria_2025-03-17.csv
[2025-03-17 07:04:20] 🧠 Memory updated: 281 total businesses seen
[2025-03-17 07:04:20] 📊 LEARNING SUMMARY
  → This run avg score: 61 | Hot: 14 | Warm: 24 | Cold: 12
  → WhatsApp hit rate: 64% | Instagram: 38% | TikTok: 11%
  → Top disqualification: has_website (44%)
[2025-03-17 07:04:20] ✅ Run complete in 4m 20s
```

---

## Roadmap

Future improvements to consider:

- [ ] **Email finder** — attempt to find a business email via Google dorking
- [ ] **Facebook detection** — check if the business has a Facebook page
- [ ] **Google Business direct API** — switch to official Places API for more stable data (requires API key)
- [ ] **Outreach tracker** — add columns to track if/when you contacted each lead and their response
- [ ] **Web dashboard** — simple local web UI to view leads and memory stats without opening CSVs
- [ ] **Multi-location parallel runs** — run multiple niche/location combinations simultaneously
- [ ] **Slack/Telegram notifications** — send a summary to a channel after each run
- [ ] **Lead decay tracking** — flag leads that have been in your CSV for 30+ days without contact

---

*Last updated: 2025-03-17 | Version 1.0*
