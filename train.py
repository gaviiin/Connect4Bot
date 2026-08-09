"""Train the value network on the Connect 4 game database.

Each CSV row is the FINAL board of a completed game plus its winner
(+1, -1, or 0 for a draw) - 96% of rows already contain the winning
four-in-a-row. A bot needs judgement about positions long before the
game is decided, so we rewind every finished game: the last piece
played always sits on top of a column and belongs to whoever moved
last, so we can peel pieces off one at a time to recover earlier
positions. Every recovered position is labeled with the game's final
outcome - the same way AlphaGo's value network learned from finished
games.

Run:  python3 train.py        (takes a few minutes; uses Apple GPU if available)
"""

import random

import numpy as np
import pandas as pd
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from connect4 import ROWS, COLS
from model import Connect4Net, encode_boards

CSV_PATH = "c4_game_database.csv"
WEIGHTS_PATH = "connect4_net.pt"
SNAPSHOTS_PER_GAME = 8   # earlier positions sampled from each game
VALIDATION_GAMES = 0.05  # fraction of games held out (split by game, not
                         # by position, so a game never leaks across sets)
EPOCHS = 3
BATCH_SIZE = 1024


def unwind_game(board):
    """Yield the board as it looked one move earlier, again and again.

    Works backwards: whoever has more pieces moved last, and their move
    must be a piece that is still on top of its column. Remove one such
    piece at random, flip whose "last move" we are undoing, repeat until
    the board is empty. When counts are equal the last mover could be
    either player (games in this database alternate who starts), so we
    flip a coin.

    Yields a live view of the working board - callers must .copy()
    anything they want to keep.
    """
    board = board.copy()
    tops = []  # row of the top piece in each column (ROWS = empty column)
    for col in range(COLS):
        filled = np.flatnonzero(board[:, col])
        tops.append(filled[0] if len(filled) else ROWS)

    p1, p2 = (board == 1).sum(), (board == -1).sum()
    mover = 1 if p1 > p2 else -1 if p2 > p1 else random.choice((1, -1))
    while True:
        candidates = [c for c in range(COLS) if tops[c] < ROWS and board[tops[c], c] == mover]
        if not candidates:
            return
        col = random.choice(candidates)
        board[tops[col], col] = 0
        tops[col] += 1
        mover = -mover
        yield board


def sample_positions(final_board, winner):
    """The final board plus a few random earlier positions, all labeled
    with the game's outcome."""
    total = int((final_board != 0).sum())
    wanted = set(random.sample(range(1, total), min(SNAPSHOTS_PER_GAME, total - 1)))
    positions = [final_board]
    pieces_left = total
    for earlier in unwind_game(final_board):
        pieces_left -= 1
        if pieces_left in wanted:
            positions.append(earlier.copy())
    return positions, [winner] * len(positions)


def load_games():
    df = pd.read_csv(CSV_PATH).dropna()  # a few rows have no winner recorded
    boards = df.iloc[:, :42].to_numpy(np.float32).astype(np.int8).reshape(-1, ROWS, COLS)
    winners = df["winner"].to_numpy(np.float32).astype(np.int8)

    # Drop the handful of corrupt rows with impossible piece counts.
    # (Either player may have started, so counts may differ by at most 1.)
    p1 = (boards == 1).sum(axis=(1, 2))
    p2 = (boards == -1).sum(axis=(1, 2))
    valid = abs(p1 - p2) <= 1
    return boards[valid], winners[valid]


def build_dataset(boards, winners):
    """Expand final boards into (position, outcome-class) training pairs."""
    all_positions, all_winners = [], []
    for board, winner in zip(boards, winners):
        positions, labels = sample_positions(board, winner)
        all_positions.extend(positions)
        all_winners.extend(labels)
    inputs = encode_boards(np.stack(all_positions))
    classes = torch.tensor(all_winners, dtype=torch.long) + 1  # -1/0/+1 -> 0/1/2
    return TensorDataset(inputs, classes)


def main():
    random.seed(0)
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    print(f"training on {device}")

    boards, winners = load_games()
    split = int(len(boards) * (1 - VALIDATION_GAMES))
    print(f"rewinding {split} training games and {len(boards) - split} validation games...")
    train_set = build_dataset(boards[:split], winners[:split])
    val_set = build_dataset(boards[split:], winners[split:])
    train_loader = DataLoader(train_set, batch_size=BATCH_SIZE, shuffle=True)
    val_loader = DataLoader(val_set, batch_size=4096)
    print(f"{len(train_set)} training positions, {len(val_set)} validation positions")

    net = Connect4Net().to(device)
    optimizer = torch.optim.Adam(net.parameters(), lr=1e-3)
    loss_fn = nn.CrossEntropyLoss()

    for epoch in range(1, EPOCHS + 1):
        net.train()
        total_loss = 0.0
        for inputs, targets in train_loader:
            inputs, targets = inputs.to(device), targets.to(device)
            optimizer.zero_grad()
            loss = loss_fn(net(inputs), targets)
            loss.backward()
            optimizer.step()
            total_loss += loss.item() * len(targets)

        net.eval()
        correct = 0
        with torch.no_grad():
            for inputs, targets in val_loader:
                inputs, targets = inputs.to(device), targets.to(device)
                correct += (net(inputs).argmax(dim=1) == targets).sum().item()

        print(
            f"epoch {epoch}: train loss {total_loss / len(train_set):.4f}, "
            f"val accuracy {correct / len(val_set):.1%}"
        )

    torch.save(net.cpu().state_dict(), WEIGHTS_PATH)
    print(f"saved weights to {WEIGHTS_PATH}")


if __name__ == "__main__":
    main()
