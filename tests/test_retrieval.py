from app.retrieval.lexical import LexicalIndex


def test_active_filter_excludes_expired_clause():
    index = LexicalIndex()
    index.add(
        chunk_id="active-15",
        text="长期健康保险产品的犹豫期不得少于15天。",
        status="active",
        clause_no="第十五条",
    )
    index.add(
        chunk_id="expired-15",
        text="长期健康保险产品的犹豫期不得少于10天。",
        status="expired",
        clause_no="第十五条",
    )
    hits = index.search("长期健康保险犹豫期不得少于多少天", top_k=8)
    assert [hit.chunk_id for hit in hits] == ["active-15"]
    assert all(hit.status == "active" for hit in hits)


def test_search_returns_lexical_only_mode():
    index = LexicalIndex()
    index.add(
        chunk_id="active-15",
        text="长期健康保险产品的犹豫期不得少于15天。",
        status="active",
        clause_no="第十五条",
    )
    hits = index.search("犹豫期", top_k=8)
    assert hits
    assert hits[0].retrieval_mode == "lexical_only"
