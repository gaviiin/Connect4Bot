"""Tests for the game rules. Run with:  python3 test_connect4.py"""

from connect4 import (
    ROWS, COLS, EMPTY, new_board, legal_moves, drop_piece, check_winner, is_full,
)


def test_new_board_is_empty():
    board = new_board()
    assert len(board) == ROWS and len(board[0]) == COLS
    assert all(cell == EMPTY for row in board for cell in row)


def test_pieces_fall_to_the_bottom():
    board = new_board()
    assert drop_piece(board, 3, 1) == 5      # first piece lands on the floor
    assert drop_piece(board, 3, -1) == 4     # next one stacks on top of it
    assert board[5][3] == 1 and board[4][3] == -1


def test_full_column_rejects_drops_and_leaves_legal_moves():
    board = new_board()
    for i in range(ROWS):
        drop_piece(board, 0, 1 if i % 2 == 0 else -1)
    assert 0 not in legal_moves(board)
    assert legal_moves(board) == [1, 2, 3, 4, 5, 6]
    try:
        drop_piece(board, 0, 1)
        assert False, "dropping into a full column should raise"
    except ValueError:
        pass


def test_horizontal_win():
    board = new_board()
    for col in range(4):
        drop_piece(board, col, 1)
    assert check_winner(board) == 1


def test_vertical_win():
    board = new_board()
    for _ in range(4):
        drop_piece(board, 2, -1)
    assert check_winner(board) == -1


def test_diagonal_down_right_win():
    board = new_board()
    # Stairs: piece at (5,0), (4,1), (3,2), (2,3) for player 1.
    for col, height in [(0, 1), (1, 2), (2, 3), (3, 4)]:
        for i in range(height - 1):
            drop_piece(board, col, -1)       # filler pieces underneath
        drop_piece(board, col, 1)
    assert check_winner(board) == 1


def test_diagonal_down_left_win():
    board = new_board()
    for col, height in [(3, 1), (2, 2), (1, 3), (0, 4)]:
        for i in range(height - 1):
            drop_piece(board, col, -1)
        drop_piece(board, col, 1)
    assert check_winner(board) == 1


def test_no_winner_on_scattered_board():
    board = new_board()
    for col, player in [(0, 1), (1, -1), (2, 1), (3, -1), (4, 1)]:
        drop_piece(board, col, player)
    assert check_winner(board) is None


def test_is_full():
    board = new_board()
    assert not is_full(board)
    for col in range(COLS):
        for i in range(ROWS):
            # Fill without making four in a row irrelevant here; just fill.
            drop_piece(board, col, 1 if (col + i) % 2 == 0 else -1)
    assert is_full(board)
    assert legal_moves(board) == []


if __name__ == "__main__":
    tests = [fn for name, fn in sorted(globals().items()) if name.startswith("test_")]
    for test in tests:
        test()
        print(f"ok  {test.__name__}")
    print(f"\n{len(tests)} tests passed")
