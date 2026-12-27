from app.compliance.numbers import check_numbers


CITATION = "长期健康保险产品的犹豫期不得少于15天。"


def test_verbatim_number_and_limit_phrase_pass():
    result = check_numbers("长期健康保险产品的犹豫期不得少于15天。", [CITATION])
    assert result.ok is True


def test_rewritten_unit_fails():
    result = check_numbers("长期健康保险产品的犹豫期不得少于15日。", [CITATION])
    assert result.ok is False


def test_changed_limit_phrase_fails():
    result = check_numbers("长期健康保险产品的犹豫期不少于15天。", [CITATION])
    assert result.ok is False


def test_number_borrowed_from_other_citation_fails():
    result = check_numbers(
        "等待期不得超过180天。",
        [CITATION, "疾病保险、医疗保险、护理保险产品的等待期不得超过180天。"],
        bound_citations=[CITATION],
    )
    assert result.ok is False
