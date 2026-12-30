"""The local embedding model. Loaded once on first use, because loading takes seconds."""

from functools import cache

EMBED_MODEL = "BAAI/bge-small-en-v1.5"  # 384 numbers per text, reads at most 512 tokens
# This model's authors recommend this instruction in front of questions, not passages.
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


@cache
def _embedder():
    from fastembed import TextEmbedding

    return TextEmbedding(EMBED_MODEL)


@cache
def _tokenizer():
    from tokenizers import Tokenizer

    return Tokenizer.from_pretrained(EMBED_MODEL)  # same tokenizer, without the 512 cut-off


def count_tokens(text: str) -> int:
    return len(_tokenizer().encode(text, add_special_tokens=False).ids)


def embed_passages(texts: list[str]) -> list[list[float]]:
    return [v.tolist() for v in _embedder().embed(texts)]


def embed_query(text: str) -> list[float]:
    return next(iter(_embedder().embed([QUERY_PREFIX + text]))).tolist()
