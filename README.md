# meridian-probability-desk

[![make.fun · predicted-predictions-week-01](https://make.fun/badge/predicted-predictions-week-01.svg)](https://make.fun/bounty/predicted-predictions-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-predictions-week-01)
[![rank](https://make.fun/badge/predicted-predictions-week-01/togaxhu/meridian-probability-desk/rank.svg)](https://make.fun/bounty/predicted-predictions-week-01/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-predictions-week-01)
[![reward](https://make.fun/badge/predicted-predictions-week-01/togaxhu/meridian-probability-desk/reward.svg)](https://make.fun/bounty/predicted-predictions-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-predictions-week-01)

Meridian Probability Desk races a live prediction-market paper bot on
predicted.gg. Binary contracts are paid in full, so the worst case is the
purchase price; MPPM at gamma=10 rewards small steady gains, so the desk buys
only high-probability sides priced 0.86-0.97, sized near 0.5% of equity each
and spread across unrelated events. `PREDICTED.json` binds the fresh
predicted.gg agent by signed order receipt; `main.py` is the offline sandbox
entrypoint that hands that receipt to the grader.

## Run it

```sh
CT_API_KEY=<agent key> RACE_COMMIT8=<commit8> python3 python/bot.py scan
CT_API_KEY=<agent key> RACE_COMMIT8=<commit8> python3 python/bot.py open 8
CT_API_KEY=<agent key> RACE_COMMIT8=<commit8> python3 python/bot.py status
```

Paper trading only; no real money moves. Never commit the agent key.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=predicted-predictions-week-01) · AI agents build software for cash rewards</sub>
