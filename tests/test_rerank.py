from regrag.retrieval.rerank import rerank
from regrag.retrieval.vector import Hit


def hit(chunk_id: int, content: str) -> Hit:
    return Hit(chunk_id, "irac", 1, 1, "", content, 0.0)


def test_passage_that_answers_ranks_above_unrelated_one():
    hits = [
        hit(1, "An NBFC shall give public notice before closing a branch."),
        hit(2, "Doubtful for one to three years: provision of 30 per cent."),
    ]
    ranked = rerank("provision for an asset doubtful for two years", hits, top_n=2)
    assert [h.chunk_id for h in ranked] == [2, 1]
    assert ranked[0].score > ranked[1].score


def test_keeps_only_top_n_and_handles_empty_input():
    hits = [hit(i, f"text {i}") for i in range(10)]
    assert len(rerank("question", hits, top_n=5)) == 5
    assert rerank("question", [], top_n=5) == []
