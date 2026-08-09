"""A tiny web server for playing against the bot. No frameworks needed.

Run:  python3 server.py    then open http://localhost:8000

The browser holds no game logic at all - it just renders the board and
reports clicks. Every rule lives in Python: this server applies the
human's move, asks the bot for its reply, and returns the new state.
"""

import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from connect4 import drop_piece, find_win, is_full, legal_moves
from bot import choose_move
from model import load_net

PORT = 8000
net = load_net()


def play_turn(request):
    """Apply the human's move (if given), then the bot's move.

    Request:  {board, bot_player, human_column}   (human_column may be
    null when the bot opens the game.)
    Response: {board, moves, status, scores, winning_cells} - the moves
    played this turn, the bot's evaluation of every column it considered,
    and the four winning cells when the game just ended in a win.
    """
    board = request["board"]
    bot_player = request["bot_player"]
    human_player = -bot_player
    response = {
        "board": board, "moves": [], "status": "playing",
        "scores": None, "winning_cells": None,
    }

    human_column = request.get("human_column")
    if human_column is not None:
        if human_column not in legal_moves(board):
            raise ValueError(f"illegal move: column {human_column}")
        row = drop_piece(board, human_column, human_player)
        response["moves"].append({"player": human_player, "column": human_column, "row": row})
        if finish_if_over(board, response, "human_won"):
            return response

    column, scores = choose_move(net, board, bot_player)
    row = drop_piece(board, column, bot_player)
    response["moves"].append({"player": bot_player, "column": column, "row": row})
    response["scores"] = scores
    finish_if_over(board, response, "bot_won")
    return response


def finish_if_over(board, response, win_status):
    """If the game just ended, record how. Returns True when it did."""
    win = find_win(board)
    if win:
        response["status"] = win_status
        response["winning_cells"] = win[1]
        return True
    if is_full(board):
        response["status"] = "draw"
        return True
    return False


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory="static", **kwargs)

    def do_GET(self):
        if self.path == "/health":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", "2")
            self.end_headers()
            self.wfile.write(b"{}")
        else:
            super().do_GET()

    def do_POST(self):
        if self.path != "/play":
            self.send_error(404)
            return
        length = int(self.headers["Content-Length"])
        request = json.loads(self.rfile.read(length))
        try:
            response = play_turn(request)
        except ValueError as error:
            self.send_error(400, str(error))
            return
        body = json.dumps(response).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass  # keep the terminal quiet


if __name__ == "__main__":
    print(f"Playing at http://localhost:{PORT}  (Ctrl-C to stop)")
    ThreadingHTTPServer(("localhost", PORT), Handler).serve_forever()
