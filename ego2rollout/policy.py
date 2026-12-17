"""Compact policy architecture from the experiment. Optional PyTorch and SciPy.

Inputs are the two 24 x 24 grayscale images and the 8-value robot state stored
in the teaching examples. A trained state dict includes the background buffer.
The release does not provide weights. No training occurs on import.
"""
import numpy as np
import torch
from scipy.spatial.transform import Rotation
from torch import nn

from .control import CHUNK


def arm_features(state):
    """Map xyz, rotation vector and finger positions to 14 normalized features."""
    state = np.asarray(state)
    if state.ndim != 2 or state.shape[1] != 8 or not np.isfinite(state).all():
        raise ValueError("Expected a finite B x 8 state array")
    position = (state[:, :3] - [-0.10, 0, 1.03]) / 0.078
    rotation = Rotation.from_rotvec(state[:, 3:6]).as_matrix() - np.diag([1, -1, -1])
    return np.column_stack((position, rotation.reshape(len(state), 9) / 0.55,
                            state[:, 6:] / 0.021)).astype(np.float32)


class CompactPolicy(nn.Module):
    """Regress ten consecutive actions, with six motion values and one gripper value."""
    def __init__(self):
        super().__init__()
        self.encoder = nn.Sequential(
            nn.Linear(2 * 24 * 24, 96), nn.SiLU(), nn.Linear(96, 64), nn.SiLU()
        )
        self.body = nn.Sequential(
            nn.Linear(14, 64), nn.SiLU(), nn.Linear(64, 64), nn.SiLU()
        )
        self.out = nn.Sequential(
            nn.Linear(128, 192), nn.SiLU(), nn.Linear(192, 192), nn.SiLU(),
            nn.Linear(192, CHUNK * 7)
        )
        self.register_buffer("bg", torch.zeros(2 * 24 * 24))

    def forward(self, arm, views):
        features = self.body(arm)
        pixels = views.flatten(1).float()
        visual = self.encoder((pixels - self.bg) / 120.0)
        return self.out(torch.cat((features, visual), 1)).view(-1, CHUNK, 7)


def imitation_loss(prediction, target):
    """The original squared error weights the residual before squaring it."""
    weights = prediction.new_tensor([1, 1, 1, 2, 2, 2, 0.32])
    return ((prediction - target) * weights).square().mean()
