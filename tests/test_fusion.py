import pytest

from regrag.retrieval.fusion import rrf
from regrag.retrieval.vector import Hit


def hit(chunk_id: int, score: float = 0.0) -> Hit:
    return Hit(chunk_id, "irac", 1, 1, "", "", score)


def test_first_in_both_lists_scores_two_over_sixty_one():
    fused = rrf([[hit(1), hit(2)], [hit(1), hit(3)]])
    assert fused[0].chunk_id == 1
    assert fused[0].score == pytest.approx(2 / 61)


def test_chunk_found_by_only_one_search_is_kept():
    fused = rrf([[hit(1)], [hit(2)]])
    assert {h.chunk_id for h in fused} == {1, 2}


def test_no_duplicates_and_best_first():
    fused = rrf([[hit(1), hit(2), hit(3)], [hit(3), hit(2), hit(1)]])
    assert sorted(h.chunk_id for h in fused) == [1, 2, 3]
    scores = [h.score for h in fused]
    assert scores == sorted(scores, reverse=True)


def test_only_rank_matters_not_the_original_scores():
    # Vector scores are 0-1 and keyword scores have no fixed range, so they are never added.
    fused = rrf([[hit(1, score=0.9)], [hit(2, score=500.0)]])
    assert fused[0].score == fused[1].score


def test_original_hits_are_not_changed():
    original = hit(1, score=0.9)
    rrf([[original]])
    assert original.score == 0.9
