"""Typed answers to the one question the assistant is waiting on (Phase 6, cause 2).

A question the assistant asks (cancel this order? see laptop bags instead?) can be answered with its
buttons or by typing. A typed answer counts only when the whole message is on a short closed list, matched
in code: "yes", "no, keep it", "haan", "nahi". Anything else is a new message, and the question is dropped.
"""

import re
from typing import Optional

YES = {
    "yes", "y", "yeah", "yep", "yup", "ya", "sure", "ok", "okay", "confirm", "go ahead", "do it", "please do",
    "yes please", "yes cancel it", "yes cancel", "cancel it", "haan", "han", "haa", "ha", "ji", "ji haan", "theek hai",
    "show me", "show them", "yes show me",
}  # fmt: skip
NO = {
    "no", "n", "nope", "nah", "no thanks", "no thank you", "dont", "don't", "keep it", "no keep it", "dont cancel",
    "don't cancel", "do not cancel", "no dont", "no don't", "nahi", "nahin", "na", "mat karo", "never mind", "nevermind",
}  # fmt: skip


FILLER = re.compile(r"^(?:(?:hmm+|um+|uh+|oh|well|actually|wait|ok|okay)\s+)+")


def yes_or_no(message: str) -> Optional[bool]:
    """True for a typed yes, False for a typed no, None for anything else (answered as a new message)."""
    text = re.sub(r"[^a-z' ]+", " ", (message or "").lower())
    text = re.sub(r"\s+", " ", text).strip()
    text = FILLER.sub("", text) if FILLER.sub("", text) else text  # "hmm actually no, keep it"
    text = re.sub(r"\s*\bplease$", "", text) if text not in YES else text
    if text in YES:
        return True
    if text in NO:
        return False
    return None
