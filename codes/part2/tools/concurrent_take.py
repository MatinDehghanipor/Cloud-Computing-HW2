"""Test concurrent POST /next requests against the shared queue."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import threading
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://localhost:9000")
    parser.add_argument("--count", type=int, default=200)
    parser.add_argument("--workers", type=int, default=200)
    args = parser.parse_args()

    if args.count < 1 or args.workers < 1:
        parser.error("count and workers must be positive")

    base = args.url.rstrip("/")
    start = threading.Event()

    def post(route, payload=None):
        data = b"" if payload is None else json.dumps(payload).encode("utf-8")
        request = Request(
            base + route,
            data=data,
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        try:
            with urlopen(request, timeout=60) as response:
                return response.status, response.read().decode("utf-8")
        except HTTPError as error:
            return error.code, error.read().decode("utf-8")
        except (URLError, OSError) as error:
            return 0, str(error)

    # Insert unique names before starting concurrent take requests.
    names = [f"take-student-{i:03d}" for i in range(args.count)]
    tickets = []
    join_errors = []

    for name in names:
        status, body = post("/join", {"name": name})
        try:
            if status != 200:
                raise ValueError
            tickets.append(int(body))
        except ValueError:
            join_errors.append({
                "name": name,
                "status": status,
                "body": body,
            })

    expected_tickets = set(range(1, args.count + 1))
    if join_errors or set(tickets) != expected_tickets:
        print(json.dumps({
            "stage": "join",
            "successful": len(tickets),
            "join_errors": join_errors,
            "tickets": tickets,
            "passed": False,
        }, indent=2))
        return 1

    # Release all /next workers at approximately the same time.
    def take():
        start.wait()
        return post("/next")

    with ThreadPoolExecutor(
        max_workers=min(args.workers, args.count)
    ) as pool:
        futures = [
            pool.submit(take)
            for _ in range(args.count)
        ]
        start.set()
        results = [future.result() for future in futures]

    taken = []
    errors = []

    for status, body in results:
        if status == 200:
            taken.append(body)
        else:
            errors.append({"status": status, "body": body})

    actual = Counter(taken)
    expected = Counter(names)

    duplicates = {
        name: count
        for name, count in actual.items()
        if count > 1
    }

    final_status, final_body = post("/next")

    report = {
        "joined": len(tickets),
        "concurrent_take_requests": args.count,
        "successful": len(taken),
        "duplicate_names": duplicates,
        "missing_names": list((expected - actual).elements()),
        "unexpected_names": list((actual - expected).elements()),
        "errors": errors,
        "final_next": {
            "status": final_status,
            "body": final_body,
        },
    }

    report["passed"] = (
        len(taken) == args.count
        and not duplicates
        and actual == expected
        and not errors
        and (final_status, final_body) == (404, "empty")
    )

    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
