from regrag.ingest.chunk import chunk_blocks, chunk_fixed
from regrag.ingest.parse import Block


def words(text: str) -> int:
    """A fake token counter for tests: one token per word."""
    return len(text.split())


def test_new_heading_starts_new_chunk():
    blocks = [
        Block("heading", "A. Definitions", 1),
        Block("text", "one two", 1),
        Block("heading", "B. Scope", 2),
        Block("text", "three four", 2),
    ]
    chunks = chunk_blocks(blocks, words, max_tokens=50)
    assert [c.content for c in chunks] == ["one two", "three four"]
    assert [c.section_path for c in chunks] == ["A. Definitions", "B. Scope"]


def test_chapter_heading_becomes_start_of_section_path():
    blocks = [
        Block("heading", "Chapter II - Prudential Norms", 1),
        Block("heading", "B. Asset Classification", 1),
        Block("text", "rule", 1),
    ]
    assert chunk_blocks(blocks, words)[0].section_path == (
        "Chapter II - Prudential Norms > B. Asset Classification"
    )


def test_text_chunks_never_exceed_max_tokens():
    blocks = [Block("text", "word " * 30, 1) for _ in range(5)]
    chunks = chunk_blocks(blocks, words, max_tokens=70)
    assert all(c.token_count <= 70 for c in chunks)
    assert sum(c.token_count for c in chunks) == 150  # nothing lost


def test_one_long_paragraph_is_split_at_sentences():
    text = " ".join(f"Sentence number {i} ends here." for i in range(20))  # 100 words
    chunks = chunk_blocks([Block("text", text, 1)], words, max_tokens=30)
    assert len(chunks) > 1
    assert all(c.token_count <= 30 for c in chunks)
    assert all(c.content.endswith(".") for c in chunks)


def test_table_is_never_split_and_keeps_its_heading():
    table = "| Period | Provision |\n| Up to one year | 20 |"
    blocks = [
        Block("heading", "Doubtful assets", 3),
        Block("text", "intro", 3),
        Block("table", table, 3),
        Block("text", "after", 3),
    ]
    chunks = chunk_blocks(blocks, words, max_tokens=2)  # smaller than the table
    assert [c.content for c in chunks] == ["intro", table, "after"]
    assert chunks[1].section_path == "Doubtful assets"


def test_page_range_covers_every_block():
    blocks = [Block("text", "end of page five", 5), Block("text", "start of six", 6)]
    chunk = chunk_blocks(blocks, words)[0]
    assert (chunk.page_start, chunk.page_end) == (5, 6)


def test_table_of_contents_lines_are_dropped():
    blocks = [
        Block("table", "| Chapter I - Preliminary ........................ | 3 |", 1),
        Block("text", "A. Applicability ............................ 4", 1),
        Block("text", "A real rule.", 4),
    ]
    assert [c.content for c in chunk_blocks(blocks, words)] == ["A real rule."]


def test_numbered_paragraph_title_does_not_become_a_section():
    blocks = [
        Block("heading", "C. Provisioning Requirements", 11),
        Block("heading", "30. Project Finance", 11),
        Block("text", "project rule", 11),
        Block("text", "32. Doubtful assets rule", 12),
    ]
    chunks = chunk_blocks(blocks, words)
    assert {c.section_path for c in chunks} == {"C. Provisioning Requirements"}
    assert chunks[0].content.startswith("30. Project Finance")




def test_fixed_chunks_stay_under_size_and_lose_no_words():
    blocks = [Block("text", "word " * 10, page) for page in range(1, 31)]  # 300 words
    chunks = chunk_fixed(blocks, words, size=50)
    assert all(c.token_count <= 50 for c in chunks)
    assert sum(c.token_count for c in chunks) == 300


def test_fixed_chunks_ignore_headings_and_split_tables():
    blocks = [
        Block("heading", "A. Definitions", 1),
        Block("text", "one two", 1),
        Block("heading", "B. Scope", 1),
        Block("table", "| a | b | c | d |", 1),
    ]
    chunks = chunk_fixed(blocks, words, size=6)
    assert chunks[0].content == "A. Definitions one two B. Scope"  # crosses a heading
    # The table is cut in two: no chunk contains the whole table.
    assert all("| a | b | c | d |" not in c.content for c in chunks)
    assert chunks[0].section_path == ""  # naive chunks know nothing about sections


def test_fixed_chunks_track_their_page_range():
    blocks = [Block("text", "a b c", 4), Block("text", "d e f", 5)]
    chunk = chunk_fixed(blocks, words, size=50)[0]
    assert (chunk.page_start, chunk.page_end) == (4, 5)