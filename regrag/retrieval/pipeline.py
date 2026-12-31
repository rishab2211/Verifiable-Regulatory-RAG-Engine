"""One entry point for every search version, so evals compare like with like."""

from regrag.retrieval.fusion import rrf
from regrag.retrieval.keyword import search_keyword
from regrag.retrieval.rerank import rerank
from regrag.retrieval.vector import Hit, search_vector

POOL = 20  # how many each search contributes before fusing


def retrieve(conn, query: str, version: str = "v0", top_n: int = 5) -> list[Hit]:
    if version == "v0":  # meaning only
        return search_vector(conn, query, k=top_n)
    if version == "kw":  # words only, for comparison
        return search_keyword(conn, query, k=top_n)
    if version == "v1":  # meaning + words, fused by rank
        fused = rrf([search_vector(conn, query, POOL), search_keyword(conn, query, POOL)])
        return fused[:top_n]
    if version == "v2":  # both searches collect candidates; the cross-encoder picks the order
        candidates = rrf([search_vector(conn, query, POOL), search_keyword(conn, query, POOL)])
        return rerank(query, candidates, top_n=top_n)
    raise ValueError(f"unknown version: {version}")
