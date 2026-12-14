---
license: cc-by-4.0
language:
- en
pretty_name: Zenless Zone Zero Redemption Codes
tags:
- games
- gaming
- zenless-zone-zero
- hoyoverse
- gacha
- redemption-codes
size_categories:
- n<1K
configs:
- config_name: default
  data_files:
  - split: train
    path: data/codes.csv
---

# Zenless Zone Zero Redemption Codes

**Charts:** [Zenless Zone Zero codes in numbers](https://ungabunga55.github.io/zzz-codes-dataset/)

Every Zenless Zone Zero (ZZZ) redemption code tracked by [zenlesscodes.com](https://zenlesscodes.com) since 2024: the codes that work today and the archive of expired ones, with rewards, Polychrome amounts, first-seen dates, expiry dates and server limits.

The snapshot is refreshed weekly from the site's free API. For live data use the API itself: `https://zenlesscodes.com/api/codes` (JSON, no key, rebuilt every 15 minutes), documented at [zenlesscodes.com/about/#api](https://zenlesscodes.com/about/#api).

## Files

| File | Contents |
|---|---|
| `data/codes.csv` | One row per code |
| `data/codes.json` | The same rows as JSON, with the snapshot date |

## Columns

| Column | Type | Meaning |
|---|---|---|
| `code` | string | The redemption code |
| `status` | string | `active` or `expired` at the snapshot date |
| `rewards` | string | What the code gives, for example `Polychrome ×60, Denny ×6,666` |
| `polychromes` | integer | Polychrome amount (0 when the code gives none) |
| `discovered_date` | date | The day the code was first seen. Empty for three early codes no source dates |
| `expired_date` | date | The day the code stopped working. Empty for active codes and for expired codes whose end date no source recorded |
| `days_active` | integer | `expired_date` minus `discovered_date`, when both are known |
| `regions` | string | Servers the code is limited to, separated by `\|` (for example `America`). Empty means every server |
| `verified_at` | datetime | Active codes only: when the code was last test-redeemed successfully on a real account |
| `verified_server` | string | The server of that test redemption |
| `source_count` | integer | How many of the tracker's sources list the code |

## How it is collected

zenlesscodes.com merges seven sources every 15 minutes (every 5 minutes around livestreams), including the community wiki and HoYoLAB's official livestream code list, and test-redeems new codes on a real account. Expired codes come from the dated history pages of the wiki and from the tracker's own records. A row with no date is kept only when two sources list it.

## Ideas

- How long does a code live? Compare livestream codes with long-running ones.
- Polychromes given away per game version or per year.
- How often are codes limited to one server?

## Use

```python
import pandas as pd
codes = pd.read_csv("data/codes.csv", parse_dates=["discovered_date", "expired_date"])
print(codes.groupby(codes.discovered_date.dt.year).polychromes.sum())
```

Client libraries for the live API: `npm install zzz-codes` and `pip install zzz-codes` ([source](https://github.com/ungabunga55/zzz-codes)).

## License and credit

[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit **zenlesscodes.com** with a link to https://zenlesscodes.com.

Unofficial fan project, not affiliated with HoYoverse. Zenless Zone Zero is a trademark of its owner.
