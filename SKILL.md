---
name: brightline
description: Search Brightline train schedules and fares between Florida stations (Orlando, West Palm Beach, Boca Raton, Fort Lauderdale, Aventura, Miami). Use when asked about Brightline trains, train times, schedules, or travel between South Florida cities by train.
---

# Brightline Train Search

## Script

`/root/clawd/skills/brightline/scripts/brightline.py`

## Commands

### Search trips
```bash
python3 scripts/brightline.py search <from> <to> <date> [--adults N] [--kids N]
```

Accepts station codes or natural names. Dates accept YYYY-MM-DD, "today", "tomorrow", or day names.

**Examples:**
```bash
python3 scripts/brightline.py search WPT Miami 2026-02-04
python3 scripts/brightline.py search "West Palm Beach" Orlando tomorrow
python3 scripts/brightline.py search Boca "Fort Lauderdale" friday --adults 2
```

Returns JSON with `query`, `count`, and `journeys` array. Each journey has:
- `train` — train number
- `departure` / `arrival` — ET times (HH:MM AM/PM)
- `duration_min` — trip duration in minutes
- `stops` — number of stops (0 = direct)
- `available` — booking availability
- `fares.smart.price` — Smart (business) class price
- `fares.premium.price` — Premium (first) class price

### List stations
```bash
python3 scripts/brightline.py stations
```

## Station Codes

| Code | City |
|------|------|
| MCO/ORL | Orlando |
| WPT/WPB | West Palm Beach |
| RRN/BOC | Boca Raton |
| FBT/FTL | Fort Lauderdale |
| AVE | Aventura |
| EKW/MIA | Miami |

## Notes

- Auth uses a public Basic token from gobrightline.com (no user credentials needed)
- Prices are per passenger
- All output is JSON for easy parsing
- Steve's home station is WPT (West Palm Beach)
