import torch
from torch import nn


class CustomerPurchaseMLP(nn.Module):
    """Binary classifier that returns one raw logit per row."""

    def __init__(self, input_size: int, hidden_sizes: tuple[int, ...] | list[int] = (64, 32), dropout: float = 0.0) -> None:
        super().__init__()
        if isinstance(input_size, bool) or not isinstance(input_size, int):
            raise TypeError("input_size must be a positive integer")
        if input_size <= 0:
            raise ValueError("input_size must be a positive integer")
        if not hidden_sizes or any(isinstance(n, bool) or not isinstance(n, int) or n <= 0 for n in hidden_sizes):
            raise ValueError("hidden_sizes must contain positive integers")
        if not 0.0 <= dropout < 1.0:
            raise ValueError("dropout must be in [0, 1)")
        self.input_size = input_size
        layers: list[nn.Module] = []
        previous = input_size
        for size in hidden_sizes:
            layers.extend([nn.Linear(previous, size), nn.ReLU()])
            if dropout:
                layers.append(nn.Dropout(dropout))
            previous = size
        layers.append(nn.Linear(previous, 1))
        self.network = nn.Sequential(*layers)

    def forward(self, inputs: torch.Tensor) -> torch.Tensor:
        if not isinstance(inputs, torch.Tensor):
            raise TypeError("inputs must be a torch.Tensor")
        if inputs.ndim != 2:
            raise ValueError(f"inputs must have shape (batch_size, {self.input_size})")
        if inputs.shape[0] == 0:
            raise ValueError("inputs must contain at least one sample")
        if inputs.shape[1] != self.input_size:
            raise ValueError(f"Expected {self.input_size} input features, got {inputs.shape[1]}")
        if not inputs.is_floating_point():
            raise TypeError("inputs must have a floating-point dtype")
        if not torch.isfinite(inputs).all():
            raise ValueError("inputs must contain only finite values")
        return self.network(inputs).squeeze(1)
