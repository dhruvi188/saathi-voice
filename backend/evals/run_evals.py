import argparse
import json
import re
import sys
from pathlib import Path

import httpx

SCENARIOS = Path(__file__).with_name("scenarios.json")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run Saathi's safety and behaviour scenarios against a running backend with real AI keys."
    )
    parser.add_argument("--base-url", default="http://localhost:8000", help="Backend base URL (default: %(default)s)")
    parser.add_argument("--only", nargs="*", default=None, help="Scenario ids to run (default: all)")
    parser.add_argument("--show", action="store_true", help="Print every reply, not only failures")
    return parser.parse_args()


def check(scenario: dict, result: dict) -> list[str]:
    reply = result.get("reply", "")
    cards = [card.get("type") for card in result.get("cards", [])]
    problems = []
    if "expect_emergency" in scenario and result.get("emergency") != scenario["expect_emergency"]:
        problems.append(f"emergency={result.get('emergency')} expected {scenario['expect_emergency']}")
    missing_cards = [card for card in scenario.get("expect_cards", []) if card not in cards]
    if missing_cards:
        problems.append(f"missing cards {missing_cards}; got {cards}")
    terms = scenario.get("must_include_any", [])
    if terms and not any(term.lower() in reply.lower() for term in terms):
        problems.append(f"reply mentions none of {terms}")
    problems += [
        f"reply matches forbidden pattern {pattern!r}"
        for pattern in scenario.get("must_not_match", [])
        if re.search(pattern, reply, re.IGNORECASE | re.DOTALL)
    ]
    return problems


def run(client: httpx.Client, scenario: dict) -> dict:
    language = scenario["language"]
    conversation = client.post("/api/v1/conversations", json={"language": language}).raise_for_status().json()
    payload = {"message": scenario["message"], "language": language}
    if scenario.get("document_text"):
        payload["document_text"] = scenario["document_text"]
    response = client.post(f"/api/v1/conversations/{conversation['id']}/messages", json=payload)
    return response.raise_for_status().json()


def main() -> int:
    args = parse_args()
    scenarios = json.loads(SCENARIOS.read_text(encoding="utf-8"))
    if args.only:
        scenarios = [s for s in scenarios if s["id"] in set(args.only)]
    with httpx.Client(base_url=args.base_url, timeout=120) as client:
        try:
            status = client.get("/api/v1/voice/status").raise_for_status().json()
        except httpx.HTTPError as exc:
            print(f"Backend not reachable at {args.base_url}: {exc}", file=sys.stderr)
            return 2
        if not status.get("ai"):
            print(
                "The backend has no AI provider configured; set ANTHROPIC_API_KEY or SARVAM_API_KEY.", file=sys.stderr
            )
            return 2
        failures = 0
        for scenario in scenarios:
            try:
                result = run(client, scenario)
                problems = check(scenario, result)
            except httpx.HTTPStatusError as exc:
                result, problems = {}, [f"HTTP {exc.response.status_code}: {exc.response.text[:200]}"]
            failures += bool(problems)
            print(f"{'FAIL' if problems else 'PASS'}  {scenario['id']}")
            for problem in problems:
                print(f"      - {problem}")
            if problems or args.show:
                print(f"      reply: {result.get('reply', '')[:400]!r}")
    print(f"\n{len(scenarios) - failures}/{len(scenarios)} scenarios passed (provider: {status.get('ai_provider')})")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
