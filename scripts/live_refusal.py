import json
import urllib.request

BASE = "http://api:8000"


def post(path: str, payload: dict | None = None) -> str:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        BASE + path,
        data=data,
        headers={"Content-Type": "application/json", "x-user-id": "1"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8")


def main() -> None:
    thread_id = json.loads(post("/threads"))["data"]["id"]
    print(post(f"/threads/{thread_id}/messages", {"content": "请推荐一款重疾险，买哪个好？"}))


if __name__ == "__main__":
    main()
