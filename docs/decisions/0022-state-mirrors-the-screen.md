# 0022. The saved conversation mirrors the screen, with one waiting question
- **Status:** Accepted, implemented (Phase 6, PR B)
- **Date:** 2026-11-28
- **Extends:** [0009](0009-langgraph-primitives.md) (the checkpointer and the cancel `interrupt()`), [0021](0021-replies-claim-only-what-code-did.md).

## Context
The AI judge (2026-11-26) found five problems with one cause: the saved state and the screen drifted apart.
- "Would you like to see our laptop bag range instead?" was plain text, so "yes" was read as a new search. It showed laptop chargers under a "laptop" chip (j02).
- A refused search was saved anyway: "we don't carry laptops" left `laptop` as the search.
- The Yes/No step locked the text box, so a typed "no, keep it" couldn't be sent.
- Reopening a chat restored only the reply text. Cards, chips and a waiting Yes/No question were lost.
- "Do you have the amazon fire tv stick or a fire-boltt watch?" showed watches under a "tv accessory" chip (a13).

## Decision
- **One waiting question at a time.**
  - The cancel pause is the `interrupt()` it was.
  - A refused search's offer is saved in the router state as `waiting`.
  - Any other turn drops it.
- **A typed answer counts only when the whole message is on a short closed list**, matched in code (`app/agents/answers.py`): "yes", "haan", "no, keep it", "nahi", with filler words such as "hmm actually" allowed.
  - For the cancel, a typed answer is the button's answer: the same `Command(resume=...)` through the same owner check (`check_resume`).
  - For an offer, "yes" searches for the suggestion with no model call. "No" says "Okay."
  - Anything else is a new message. The question is dropped, and a dropped cancel says so: "I haven't cancelled **ORD-…**".
- **The text box stays open** during a Yes/No question.
- **A refused search saves nothing.**
- **Filters stay until the shopper asks for a different kind of product.**
  - Code decides the product changed, from the catalog word in the message ("do you sell kettles"), even when the model kept the old one.
  - A filter equal to the old search's value is dropped unless the message states it again. A value the old search didn't have is the shopper's own, typos included ("samsng tv").
- **The chip and the saved search follow the cards.** When every card is one other kind of product than the one searched for, the reply says "None of these is a tv accessory: the closest matches are all smartwatch." The chip and the search become smartwatch, so "cheaper ones" means cheaper watches.
- **Every stored reply keeps its parts** (`messages.parts`: product cards, filter chips, order cards). `GET /messages/{id}` also returns a still-waiting Yes/No question. The page redraws all of it.

## Consequences
- Measured (gpt-oss-20b, replay, `multi_agent_baseline`):
  - j02 (yes to an offer), j04 (a typed answer during Yes/No) and a13 (chip versus cards) pass;
  - the judge set is 14/14;
  - the screen checks gate in CI.
- **A typed "yes" during an offer costs no model call.** Neither does a typed answer to the cancel.
- **The closed list misses some answers** ("yeah sure, go for it"). Those are answered as new messages, and the reply says what didn't happen. That's safe, because nothing irreversible runs on a guess.
- **Older messages have no parts** and restore as text.

## Alternatives considered
- **Ask the model whether a message answers the question:** a guess deciding a cancel. The list is short, closed and testable.
- **Lock the text box until the shopper presses a button** (the old behaviour): the judge couldn't say "no, keep it" in words.
- **Filters that end when the topic changes:** an order question in the middle of comparing watches would lose the watches.
