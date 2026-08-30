"""
Some smaller open-weight models occasionally emit tool-call JSON that's
missing a closing brace/bracket, or has a stray trailing character, when the
generation is cut off right at the end of a long structured response. Rather
than fail the whole upload on a single truncated character, this makes a
best-effort repair by trimming back to the last complete object and closing
any unbalanced braces/brackets before giving up.
"""

import json


def parse_records(raw_arguments: str) -> list[dict]:
    raw_arguments = raw_arguments.strip()
    try:
        return json.loads(raw_arguments)["records"]
    except (json.JSONDecodeError, KeyError, TypeError):
        pass

    repaired = raw_arguments.rstrip("\\ \n\t")
    for _ in range(5):
        open_braces = repaired.count("{") - repaired.count("}")
        open_brackets = repaired.count("[") - repaired.count("]")
        candidate = repaired + ("]" * max(open_brackets, 0)) + ("}" * max(open_braces, 0))
        try:
            return json.loads(candidate)["records"]
        except (json.JSONDecodeError, KeyError, TypeError):
            last_close = repaired.rfind("}")
            if last_close == -1:
                raise ValueError("Could not parse LLM JSON output") from None
            repaired = repaired[: last_close + 1]

    raise ValueError("Could not parse LLM JSON output")
