"""Exercise the local API bridge with synthetic HTTP responses and no network."""

import asyncio
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import httpx
import bridge


class Gateway(unittest.TestCase):
    def test_roles(self):
        for role, model in [
            ("agent51", "S5.1"),
            ("judge", "deepseek/deepseek-v4.1-flash"),
        ]:
            body = bridge.clean(
                role,
                dict(model=model, messages=[{"role": "user", "content": "example"}]),
            )
            if role == "judge":
                self.assertEqual(body["temperature"], 0.1)
            else:
                self.assertEqual(body["max_tokens"], 65536)
                self.assertEqual(body["reasoning_effort"], "xhigh")
            with self.assertRaises(ValueError):
                bridge.clean(role, dict(model="other", messages=[{}]))

    def test_coding(self):
        async def exercise():
            calls = []

            def provider(request):
                body = json.loads(request.content)
                calls.append(body)
                self.assertEqual(body["thinking_token_budget"], -1)
                self.assertEqual(body["presence_penalty"], 1.5)
                self.assertEqual(body["model"], "S5.1")
                self.assertFalse(body["stream"])
                return httpx.Response(
                    200,
                    json={
                        "model": "S5.1",
                        "id": "test",
                        "choices": [
                            {
                                "finish_reason": "stop",
                                "message": {"role": "assistant", "content": "ok"},
                            }
                        ],
                        "usage": {"prompt_tokens": 7, "completion_tokens": 5},
                    },
                )

            with (
                TemporaryDirectory() as tmp,
                patch.dict(os.environ, {"S51_RECEIPTS": tmp}),
            ):
                async with httpx.AsyncClient(
                    transport=httpx.MockTransport(provider),
                    base_url="https://example.invalid",
                ) as api:
                    app = bridge.bridge("coding", api)
                    async with httpx.AsyncClient(
                        transport=httpx.ASGITransport(app=app), base_url="http://local"
                    ) as client:
                        path = "/" + "1" * 32 + "/v1/"
                        self.assertEqual(
                            (await client.get(path + "models")).json()["data"][0]["id"],
                            "s51",
                        )
                        for stream in (True, False):
                            r = await client.post(
                                path + "chat/completions",
                                json={
                                    "model": "s51",
                                    "messages": [{"role": "user", "content": "test"}],
                                    "stream": stream,
                                },
                            )
                            self.assertEqual(r.status_code, 200)
                            self.assertIn("ok", r.text)
                            if stream:
                                self.assertIn("[DONE]", r.text)
                        self.assertEqual(len(calls), 2)
                        rows = [
                            json.loads(x)
                            for x in next(Path(tmp).glob("*.jsonl"))
                            .read_text()
                            .splitlines()
                        ]
                        self.assertEqual(sum(r["input"] for r in rows), 14)
                        self.assertFalse(any("messages" in r for r in rows))

        asyncio.run(exercise())


if __name__ == "__main__":
    unittest.main()
