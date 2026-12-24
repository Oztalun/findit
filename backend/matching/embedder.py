"""Image embeddings. settings.EMBEDDER names the class; tests swap in a fake."""

from functools import lru_cache

import numpy as np
from django.conf import settings
from django.utils.module_loading import import_string


@lru_cache(maxsize=None)
def _load(path):
    return import_string(path)()


def embed(image):
    """Return the L2-normalised float32 vector of a PIL image."""
    vector = np.asarray(_load(settings.EMBEDDER).embed(image.convert("RGB")), dtype=np.float32)
    return vector / np.linalg.norm(vector)
