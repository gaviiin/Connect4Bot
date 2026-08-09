"""The value network: a small CNN that predicts who will win a position.

Given a board it outputs three scores, one per possible outcome:
class 0 = player -1 wins, class 1 = draw, class 2 = player +1 wins.
Convolutions suit Connect 4 well because wins are local spatial
patterns (four in a line) that can appear anywhere on the board.
"""

import numpy as np
import torch
from torch import nn

from connect4 import ROWS, COLS


class Connect4Net(nn.Module):
    def __init__(self):
        super().__init__()
        self.layers = nn.Sequential(
            nn.Conv2d(2, 64, kernel_size=3, padding=1), nn.ReLU(),
            nn.Conv2d(64, 64, kernel_size=3, padding=1), nn.ReLU(),
            nn.Conv2d(64, 64, kernel_size=3, padding=1), nn.ReLU(),
            nn.Flatten(),
            nn.Linear(64 * ROWS * COLS, 128), nn.ReLU(),
            nn.Linear(128, 3),
        )

    def forward(self, x):
        return self.layers(x)


def encode_boards(boards):
    """Turn boards of -1/0/+1 cells into the network's input tensor.

    Input:  array of shape (N, 6, 7).
    Output: float tensor of shape (N, 2, 6, 7) - one plane marking each
    player's pieces.

    We deliberately do not tell the network whose turn it is: the bot
    only ever compares sibling positions where the same player is about
    to move, so the network can rank them without knowing which player
    that is. (The dataset also alternates who moved first, so the turn
    cannot be recovered from piece counts anyway.)
    """
    boards = np.asarray(boards, dtype=np.float32)
    p1 = (boards == 1).astype(np.float32)
    p2 = (boards == -1).astype(np.float32)
    return torch.from_numpy(np.stack([p1, p2], axis=1))


def predict_values(net, boards):
    """Expected outcome of each board in [-1, +1], from player +1's view.

    +1 means "player +1 surely wins", -1 means "player -1 surely wins".
    Computed as P(+1 wins) - P(-1 wins) from the network's softmax.
    """
    with torch.no_grad():
        probs = torch.softmax(net(encode_boards(boards)), dim=1)
    return (probs[:, 2] - probs[:, 0]).numpy()


def load_net(path="connect4_net.pt"):
    net = Connect4Net()
    net.load_state_dict(torch.load(path, map_location="cpu"))
    net.eval()
    return net
