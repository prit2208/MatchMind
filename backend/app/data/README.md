# Match Data

MatchMind trains on historical English Premier League match data from
[football-data.co.uk](https://www.football-data.co.uk/englandm.php), which
publishes one CSV per season under stable URLs.

## Download the data

From `backend/`:

```bash
python -m scripts.download_data --seasons 2122 2223 2324 2425 --out app/data
```

This drops four CSVs (`E0_2122.csv`, `E0_2223.csv`, `E0_2324.csv`,
`E0_2425.csv`) into this directory. Add or remove seasons as you like; more
seasons = more training data but training takes longer.

## CSV columns we actually use

The CSVs are wide (60+ columns of betting odds and shot stats). The data
loader only keeps the ones we need:

| Column      | Meaning                                          |
| ----------- | ------------------------------------------------ |
| `Date`      | Match date (DD/MM/YY or DD/MM/YYYY)              |
| `HomeTeam`  | Home team name                                   |
| `AwayTeam`  | Away team name                                   |
| `FTHG`      | Full-time home goals                             |
| `FTAG`      | Full-time away goals                             |
| `FTR`       | Full-time result (`H`, `D`, or `A`)              |

Everything else is ignored.

## Bundled sample

A small `sample_seed.csv` with one synthetic season is included so the
project trains end-to-end out of the box. **Replace it with real data
before evaluating** - the bundled sample is just enough to verify the
pipeline works.

## License & attribution

football-data.co.uk is free for academic and non-commercial use. Cite it
in your portfolio:

> *Football-Data.co.uk*. Historical Football Results and Betting Odds Data.
> Available at https://www.football-data.co.uk/
