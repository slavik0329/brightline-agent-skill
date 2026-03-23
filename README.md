# Brightline Train Search

A Claude Code skill for searching Brightline train schedules and fares between Florida stations.

## Supported Stations

| Code | City |
|------|------|
| MCO/ORL | Orlando |
| WPT/WPB | West Palm Beach |
| RRN/BOC | Boca Raton |
| FBT/FTL | Fort Lauderdale |
| AVE | Aventura |
| EKW/MIA | Miami |

## Usage

### Search trips

```bash
python3 scripts/brightline.py search <from> <to> <date> [--adults N] [--kids N]
```

Accepts station codes or natural names. Dates accept `YYYY-MM-DD`, `today`, `tomorrow`, or day names.

```bash
python3 scripts/brightline.py search WPT Miami 2026-02-04
python3 scripts/brightline.py search "West Palm Beach" Orlando tomorrow
python3 scripts/brightline.py search Boca "Fort Lauderdale" friday --adults 2
```

### List stations

```bash
python3 scripts/brightline.py stations
```

## Output

Returns JSON with `query`, `count`, and `journeys` array. Each journey includes:

- `train` — train number
- `departure` / `arrival` — ET times (HH:MM AM/PM)
- `duration_min` — trip duration in minutes
- `stops` — number of stops (0 = direct)
- `available` — booking availability
- `fares.smart.price` — Smart (business) class price
- `fares.premium.price` — Premium (first) class price

When run interactively (TTY), output is human-readable. When piped, output is JSON.

## Requirements

- Python 3
- `requests` library

## Notes

- Auth uses a public Basic token from gobrightline.com — no user credentials or PII
- Prices are per passenger
