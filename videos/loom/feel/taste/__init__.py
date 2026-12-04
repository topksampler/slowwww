"""Taste: the system tries things, says garbage or genius BEFORE its director hears them, records what he said, and builds the next try on what landed.
  ledger.py  what was tried, the bet, his reaction, the parent it descends from, the running score of bets
  critic.py  the bet: a verdict on his scale with a reason, made only from his past reactions (never from the try's own author)
  wild.py    the next tries: each descends from something that landed and bends it; a share are mad on purpose
  python3 -m feel.taste score | tree | backtest | try ID "what was tried" --parent P [--facts FILE] | react ID VERDICT "his words" | next "scene brief" [--n 4 --mad 1]"""
