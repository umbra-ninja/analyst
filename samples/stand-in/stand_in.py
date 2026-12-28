#!/usr/bin/env python3
"""A stand-in for Claude Code that answers slowly with made-up text.

It lets a person try Axio Analyst without an account. It asks no service and
opens no connection: it reads the prompt from stdin, takes one address out of
it, and prints a fixed answer in Claude Code's stream format. The answer holds
pictures that must not load. If one did, a red square would show.
"""

import base64
import json
import os
import re
import sys
import time
from pathlib import Path

PICTURE = Path(__file__).resolve().with_name("red-square.png")
CHUNK_CHARS = 24
DEFAULT_DELAY_SECONDS = 0.5


def cited_address(prompt: str) -> str:
    """The last address of the first context item, so a click visibly moves."""
    snapshot = prompt.partition("Context snapshot:")[2]
    first_item = snapshot.partition("\n## ")[2].partition("\n## ")[0]
    addresses = re.findall(r"^(0x[0-9a-f]+): ", first_item, re.MULTILINE)
    return addresses[-1] if addresses else "0x0"


def answer(prompt: str) -> str:
    encoded = base64.b64encode(PICTURE.read_bytes()).decode("ascii")
    return f"""**This is made-up text from the stand-in program.** No AI service was asked.

The address to click is {cited_address(prompt)}. The address 0xffffffffffffffff is wrong on purpose.

Three pictures follow. None of them may show a red square:

- ![local file]({PICTURE.as_uri()})
- ![data address](data:image/png;base64,{encoded})
- ![web address](http://127.0.0.1:9/red-square.png)

An [ordinary link](http://127.0.0.1:9/) must not open anything.

```c
if (a < b && b > 0) {{ return 1; }}
```

The rest is filler, so that there is time to press Stop. The stand-in did not
look at the function. It counts to ten instead: one, two, three, four, five,
six, seven, eight, nine, ten. This is the end of the answer."""


def emit(event: dict) -> None:
    print(json.dumps(event), flush=True)


def main() -> int:
    prompt = sys.stdin.buffer.read().decode("utf-8", "replace")
    delay = float(os.environ.get("AXIO_STAND_IN_DELAY", DEFAULT_DELAY_SECONDS))
    text = answer(prompt)
    emit({"type": "system", "model": "stand-in"})
    for start in range(0, len(text), CHUNK_CHARS):
        time.sleep(delay)
        emit({
            "type": "stream_event",
            "event": {
                "type": "content_block_delta",
                "delta": {"type": "text_delta", "text": text[start:start + CHUNK_CHARS]},
            },
        })
    emit({"type": "result", "is_error": False, "result": text})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
