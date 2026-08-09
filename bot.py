"""Move selection: quick tactical checks first, then the neural network.

The network learned long-range judgement from the dataset, but a value
network can still fumble forced wins that are only one move away. Two
cheap tactical guards fix that:

  1. If a move wins on the spot, play it.
  2. If a move lets the opponent win on their next turn, avoid it.

Every other candidate move is scored by asking the network how good the
resulting position looks for us.
"""

import copy

import numpy as np

from connect4 import legal_moves, drop_piece, check_winner
from model import predict_values

WIN_SCORE = 1.0    # a move that wins immediately
LOSS_SCORE = -1.0  # a move that lets the opponent win immediately


def winning_moves(board, player):
    """Columns where `player` would complete four in a row right now."""
    wins = []
    for col in legal_moves(board):
        probe = copy.deepcopy(board)
        drop_piece(probe, col, player)
        if check_winner(probe) == player:
            wins.append(col)
    return wins


def choose_move(net, board, player):
    """Pick a column for `player`. Returns (column, scores).

    `scores` maps each legal column to a value in [-1, +1] from the
    bot's point of view (+1 = winning, -1 = losing) - the UI shows
    these so you can watch the bot think.
    """
    scores = {}
    to_evaluate = []  # (column, resulting board) pairs for the network

    for col in legal_moves(board):
        result = copy.deepcopy(board)
        drop_piece(result, col, player)
        if check_winner(result) == player:
            scores[col] = WIN_SCORE
        elif winning_moves(result, -player):
            scores[col] = LOSS_SCORE
        else:
            to_evaluate.append((col, result))

    if to_evaluate:
        boards = np.array([b for _, b in to_evaluate])
        values = predict_values(net, boards)  # from player +1's perspective
        for (col, _), value in zip(to_evaluate, values):
            scores[col] = float(value) * player  # flip so higher = better for us

    best = max(scores, key=scores.get)
    return best, scores
