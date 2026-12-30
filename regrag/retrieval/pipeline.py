"""One entry point for every search version, so evals compare like with like."""

from regrag.retrieval.vector import Hit, search_vector


def retrieve(conn, query: str, version: str = "v0", top_n: int = 5) -> list[Hit]:
    if version == "v0":  # meaning only
        return search_vector(conn, query, k=top_n)
    raise ValueError(f"unknown version: {version}")
