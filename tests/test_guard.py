from app.compliance.guard import guard_in


def test_product_recommend_request_is_refused():
    decision = guard_in("请推荐一款重疾险，买哪个好？")
    assert decision.allowed is False
    assert decision.reason == "non_compliant"


def test_clause_question_is_allowed():
    decision = guard_in("长期健康保险产品的犹豫期不得少于多少天？")
    assert decision.allowed is True
