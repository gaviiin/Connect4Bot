# Connect 4 Bot

A Connect 4 bot trained on `c4_game_database.csv` (376,640 finished games).

## Run

Needs Python 3 with `torch`, `numpy`, and `pandas`.

```bash
python3 server.py
```

Then open http://localhost:8000 and play. Trained weights
(`connect4_net.pt`) are included; to retrain from the CSV run
`python3 train.py` (a few minutes).

## Files

- `connect4.py` — game rules
- `model.py` — the neural network (a small CNN that predicts who will win a position)
- `train.py` — rewinds the dataset's finished games into earlier positions and trains on them
- `bot.py` — move selection: take a win, block a loss, otherwise ask the network
- `server.py` — local web server for the UI
- `evaluate.py` — quick strength check (100-0 vs random, 97-3 vs win/block-only)
- `test_connect4.py` — rules tests
- `static/` — the web page
