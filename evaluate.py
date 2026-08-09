"""Sanity-check the bot's strength with quick automated matches.

Two reference opponents:
  random   - plays any legal column
  tactical - takes an immediate win, blocks an immediate loss, otherwise random

The network bot should crush `random` and clearly beat `tactical`
(which never plans more than one move ahead). Colors and who starts
alternate between games so neither side gets a built-in advantage.

Run:  python3 evaluate.py
"""

import random

from connect4 import new_board, legal_moves, drop_piece, check_winner, is_full
from bot import choose_move, winning_moves
from model import load_net

GAMES_PER_OPPONENT = 100


def random_player(board, player):
    return random.choice(legal_moves(board))


def tactical_player(board, player):
    wins = winning_moves(board, player)
    if wins:
        return wins[0]
    threats = winning_moves(board, -player)
    if threats:
        return threats[0]
    return random.choice(legal_moves(board))


def play_game(move_fn_by_player, first_player):
    """Play one game; returns the winning player (1 or -1) or 0 for a draw."""
    board = new_board()
    player = first_player
    while True:
        col = move_fn_by_player[player](board, player)
        drop_piece(board, col, player)
        if check_winner(board):
            return player
        if is_full(board):
            return 0
        player = -player


def run_match(net, opponent, label):
    results = {"bot": 0, "draw": 0, "opponent": 0}
    for game in range(GAMES_PER_OPPONENT):
        bot_player = 1 if game % 2 == 0 else -1     # alternate colors
        first_player = 1 if game % 4 < 2 else -1    # and who starts
        bot = lambda board, player: choose_move(net, board, player)[0]
        players = {bot_player: bot, -bot_player: opponent}
        winner = play_game(players, first_player)
        if winner == bot_player:
            results["bot"] += 1
        elif winner == 0:
            results["draw"] += 1
        else:
            results["opponent"] += 1
    print(
        f"vs {label:8s}  bot wins {results['bot']:3d}   "
        f"draws {results['draw']:3d}   losses {results['opponent']:3d}"
    )


if __name__ == "__main__":
    random.seed(1)
    net = load_net()
    run_match(net, random_player, "random")
    run_match(net, tactical_player, "tactical")
