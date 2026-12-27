import json
import time
import urllib.request

BASE = "http://api:8000"


def post(path: str, payload: dict | None = None) -> tuple[int, str]:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        BASE + path,
        data=data,
        headers={"Content-Type": "application/json", "x-user-id": "1"},
        method="POST",
    )
    started = time.perf_counter()
    with urllib.request.urlopen(request, timeout=60) as response:
        body = response.read().decode("utf-8")
        return response.status, body, time.perf_counter() - started


def main() -> None:
    _, created, _ = post("/threads")
    thread_id = json.loads(created)["data"]["id"]
    status, body, elapsed = post(
        f"/threads/{thread_id}/messages",
        {"content": "长期健康保险产品的犹豫期不得少于多少天？"},
    )
    print(f"status={status}")
    print(f"elapsed_s={elapsed:.3f}")
    print(body)


if __name__ == "__main__":
    main()
