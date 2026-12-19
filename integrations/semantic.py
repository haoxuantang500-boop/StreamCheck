"""Compare the installed Semantic Kernel Ollama connector without contacting a server.

Input is a saved Ollama NDJSON response with complete, indexless calls. Only the
HTTP client's chat method is mocked. Parsing and message addition use the package.
"""

from __future__ import annotations

import asyncio
import json
import operator
import sys
from functools import reduce
from importlib.metadata import version
from unittest.mock import AsyncMock, patch

from semantic_kernel.connectors.ai.ollama import (
    OllamaChatCompletion,
    OllamaChatPromptExecutionSettings,
)
from semantic_kernel.contents import ChatHistory, FunctionCallContent


def functions(message):
    return [
        {"name": item.name, "arguments": item.arguments}
        for item in message.items
        if isinstance(item, FunctionCallContent)
    ]


async def run(request):
    if request["format"] != "ndjson":
        raise ValueError("Expected Ollama NDJSON")
    # Replay the same byte partition before interpreting each complete Ollama event.
    frames = []
    pending = ""
    for piece in request["chunks"]:
        pending += piece
        while "\n" in pending:
            line, pending = pending.split("\n", 1)
            if line.strip():
                frames.append(json.loads(line))
    if pending.strip():
        frames.append(json.loads(pending))
    if not frames or not frames[-1].get("done"):
        raise ValueError("Expected a complete Ollama response")
    calls = [call for frame in frames for call in frame.get("message", {}).get("tool_calls", [])]
    final = {
        "model": "local",
        "message": {"role": "assistant", "content": "", "tool_calls": calls},
        "done": True,
    }

    async def events():
        for frame in frames:
            yield frame

    with patch("ollama.AsyncClient.chat", new_callable=AsyncMock) as chat:
        service = OllamaChatCompletion(ai_model_id="local")
        history = ChatHistory()
        settings = OllamaChatPromptExecutionSettings()
        chat.return_value = final
        batch = await service._inner_get_chat_message_contents(history, settings)
        chat.return_value = events()
        parts = [
            message
            async for group in service._inner_get_streaming_chat_message_contents(history, settings)
            for message in group
        ]
        merged = reduce(operator.add, parts)
        # The combined call list becomes observable at the end of reduction.
        deltas = [
            {"chunk": len(request["chunks"]), "index": i, **call}
            for i, call in enumerate(functions(merged))
        ]
        return {
            "engine": "Semantic Kernel · Ollama",
            "version": version("semantic-kernel"),
            "batch": functions(batch[0]),
            "deltas": deltas,
        }


if __name__ == "__main__":
    json.dump(asyncio.run(run(json.load(sys.stdin))), sys.stdout)
