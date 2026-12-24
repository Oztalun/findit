"""Model-free embedder for tests: a coarse 4x4 colour thumbnail."""

import numpy as np


class FakeEmbedder:
    def embed(self, image):
        return np.asarray(image.resize((4, 4)), dtype=np.float32).ravel() - 127.5
