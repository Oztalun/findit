import numpy as np


def to_blob(vectors):
    return np.asarray(vectors, dtype=np.float32).tobytes()


def best_similarities(queries, blobs):
    """For each stored vector, its highest cosine similarity to any query.

    queries: (n, dim) normalised vectors. blobs: normalised vectors from to_blob.
    """
    stored = np.frombuffer(b"".join(blobs), dtype=np.float32).reshape(len(blobs), -1)
    return (stored @ np.asarray(queries, dtype=np.float32).T).max(axis=1)


def split_blob(blob, count):
    return np.frombuffer(bytes(blob), dtype=np.float32).reshape(count, -1)
