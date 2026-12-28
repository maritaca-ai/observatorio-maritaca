"""Enforce accepted tool actions per turn and per trajectory, preserving tool-call IDs."""

import asyncio
import json
from .core import read_json, write_json


async def execute_turn(search, folder, tool_root, calls, used, protocol, finalizing):
    remaining = max(0, protocol["max_tool_calls"] - used)
    allowed = (
        0
        if finalizing
        else min(remaining, protocol["max_tool_calls_per_turn"], len(calls))
    )
    locks = {}

    async def execute(index, call):
        path = folder / f"tool-{index:03d}.json"
        if index < allowed:
            reason = None
        elif finalizing or remaining <= allowed:
            reason = "total"
        else:
            reason = "turn"
        if path.exists():
            record = read_json(path)
            if record["call"] != call or record["skipped"] != reason:
                raise ValueError("Tool choice or limit changed during resume")
            output = record["output"]
        else:
            if reason == "total":
                output = {
                    "error": "Research tool budget exhausted; finish using collected evidence."
                }
            elif reason == "turn":
                output = {
                    "error": "Not executed. Limit of 5 tool calls per turn. You can request further tools next turn."
                }
            else:
                # Serper caches different chunks of the same URL in one folder.
                # Serialize those calls to avoid racing cache writes. Keep output in request order.
                try:
                    url = (
                        json.loads(call["function"]["arguments"]).get("url")
                        if call["function"]["name"] == "webpage_scraping"
                        else None
                    )
                except (TypeError, ValueError, KeyError, AttributeError):
                    url = None
                key = url if isinstance(url, str) else index
                async with locks.setdefault(key, asyncio.Lock()):
                    output = await search.execute(
                        call, tool_root / f"{int(folder.name):04d}-{index:03d}"
                    )
            write_json(path, {"call": call, "output": output, "skipped": reason})
        return {
            "role": "tool",
            "tool_call_id": call["id"],
            "content": json.dumps(output, ensure_ascii=False),
        }

    replies = await asyncio.gather(*(execute(i, calls[i]) for i in range(allowed)))
    for index in range(allowed, len(calls)):
        replies.append(await execute(index, calls[index]))
    if replies and protocol.get("budget_feedback"):
        # Add one runner-controlled field after the whole batch, never to the raw receipt.
        left = remaining - allowed
        limit = min(left, protocol["max_tool_calls_per_turn"])
        output = json.loads(replies[-1]["content"])
        assert isinstance(output, dict) and "research_budget" not in output
        output["research_budget"] = {
            "remaining_tool_calls": left,
            "total_tool_calls": protocol["max_tool_calls"],
            "max_tool_calls_next_turn": 0 if finalizing else limit,
        }
        replies[-1]["content"] = json.dumps(output, ensure_ascii=False)
    return replies, allowed
