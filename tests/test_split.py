from app.ingest.split import split_markdown


SAMPLE = """# 健康保险管理办法

## 第十五条 长期健康保险产品应当设置合同犹豫期，并在保险条款中列明投保人在犹豫期内的权利。长期健康保险产品的犹豫期不得少于15天。

## 第二十七条 疾病保险、医疗保险、护理保险产品的等待期不得超过180天。
"""


def test_split_keeps_clause_number_and_verbatim_waiting_period():
    chunks = split_markdown(SAMPLE)
    waiting = next(chunk for chunk in chunks if chunk.clause_no == "第二十七条")
    assert "不得超过180天" in waiting.text
    assert "180天" in waiting.text


def test_split_does_not_rewrite_hesitation_period_unit():
    chunks = split_markdown(SAMPLE)
    hesitation = next(chunk for chunk in chunks if chunk.clause_no == "第十五条")
    assert "不得少于15天" in hesitation.text
    assert "15日" not in hesitation.text
