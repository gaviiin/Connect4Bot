"""Connect 4 game rules.

The board is a 6x7 grid stored as a list of rows, top row first.
Cells hold 1 (first player), -1 (second player), or 0 (empty).
"""

ROWS, COLS = 6, 7
EMPTY = 0

# The four line directions that matter for a win: right, down, and the
# two diagonals. (Left/up are covered by scanning from the other end.)
DIRECTIONS = [(0, 1), (1, 0), (1, 1), (1, -1)]


def new_board():
    return [[EMPTY] * COLS for _ in range(ROWS)]


def legal_moves(board):
    """Columns that still have room, i.e. whose top cell is empty."""
    return [col for col in range(COLS) if board[0][col] == EMPTY]


def drop_piece(board, col, player):
    """Drop a piece into a column; it falls to the lowest empty cell.

    Modifies the board in place and returns the row the piece landed in.
    """
    for row in range(ROWS - 1, -1, -1):
        if board[row][col] == EMPTY:
            board[row][col] = player
            return row
    raise ValueError(f"column {col} is full")


def find_win(board):
    """Return (player, [four (row, col) cells]) for a winning line, or None."""
    for row in range(ROWS):
        for col in range(COLS):
            player = board[row][col]
            if player == EMPTY:
                continue
            for dr, dc in DIRECTIONS:
                if (
                    0 <= row + 3 * dr < ROWS
                    and 0 <= col + 3 * dc < COLS
                    and all(board[row + i * dr][col + i * dc] == player for i in range(1, 4))
                ):
                    return player, [(row + i * dr, col + i * dc) for i in range(4)]
    return None


def check_winner(board):
    """Return 1 or -1 if that player has four in a row, else None."""
    win = find_win(board)
    return win[0] if win else None


def is_full(board):
    return not legal_moves(board)
