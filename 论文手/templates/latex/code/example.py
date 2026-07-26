"""Minimal appendix example; replace with the verified project entrypoint."""


def predict(x: float, beta_0: float, beta_1: float) -> float:
    """Evaluate the demonstration linear relation."""
    return beta_0 + beta_1 * x


if __name__ == "__main__":
    print(predict(2.0, beta_0=1.0, beta_1=0.5))
