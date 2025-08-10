import re
from typing import List

REPLACER = "[REDACTED]"

def redact_personal_info(text: str, patterns: List[str]) -> str:
    redacted = text
    for pat in patterns:
        try:
            redacted = re.sub(pat, REPLACER, redacted)
        except re.error:
            continue
    return redacted
