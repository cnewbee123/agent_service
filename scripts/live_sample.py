import json
import time
import urllib.request

BASE = "http://api:8000"
QUESTIONS = [
    "长期健康保险产品的犹豫期不得少于多少天？",
    "疾病保险、医疗保险、护理保险产品的等待期上限是多少？",
    "健康保险产品提供健康管理服务，分摊成本上限是多少？",
]


def post_stream(path: str, payload: dict):
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        BASE + path,
        data=data,
        headers={"Content-Type": "application/json", "x-user-id": "1"},
        method="POST",
    )
    started = time.perf_counter()
    first_sentence = None
    raw = b""
    with urllib.request.urlopen(request, timeout=60) as response:
        while True:
            piece = response.read(256)
            if not piece:
                break
            raw += piece
            if first_sentence is None and b"event: sentence" in raw:
                first_sentence = time.perf_counter() - started
    return time.perf_counter() - started, first_sentence, raw.decode("utf-8")


def main() -> None:
    for question in QUESTIONS:
        created = urllib.request.urlopen(
            urllib.request.Request(
                BASE + "/threads",
                data=b"",
                headers={"x-user-id": "1"},
                method="POST",
            ),
            timeout=15,
        ).read().decode("utf-8")
        thread_id = json.loads(created)["data"]["id"]
        total, first, body = post_stream(
            f"/threads/{thread_id}/messages", {"content": question}
        )
        answer = ""
        for line in body.replace("\r\n", "\n").split("\n"):
            if line.startswith("data:") and '"answer"' in line:
                answer = json.loads(line[5:].strip()).get("answer", "")
        print(f"Q={question}")
        print(f"first_sentence_s={None if first is None else round(first, 3)}")
        print(f"total_s={total:.3f}")
        print(answer)
        print("---")


if __name__ == "__main__":
    main()
