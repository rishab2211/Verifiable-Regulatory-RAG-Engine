from regrag.ingest.parse import Block, page_texts


def test_page_texts_joins_in_order_and_keeps_pages_separate():
    blocks = [
        Block(kind="heading", text="Chapter I", page=1),
        Block(kind="text", text="First rule.", page=1),
        Block(kind="text", text="Second rule.", page=2),
    ]
    assert page_texts(blocks) == {1: "Chapter I\nFirst rule.", 2: "Second rule."}
