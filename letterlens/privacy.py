"""Hide personal identifiers before anything is shown, stored or shared."""

import json
import re

NRIC_RE = re.compile(r"\b([STFGM])\d{4}(\d{3}[A-Z])\b", re.IGNORECASE)


def mask_nric(text: str) -> str:
    """S1234567D -> S****567D, so the screen never shows a full NRIC/FIN."""
    return NRIC_RE.sub(lambda m: f"{m.group(1).upper()}****{m.group(2).upper()}", text)


def mask_everywhere(data):
    """Mask NRICs in every string inside a dict or list."""
    return json.loads(mask_nric(json.dumps(data, ensure_ascii=False)))
