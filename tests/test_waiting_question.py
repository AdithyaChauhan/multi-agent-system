"""One waiting question at a time (Phase 6, cause 2): typed answers, offers, and filters that follow the screen."""

from types import SimpleNamespace
from unittest.mock import patch

import pytest
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

import app.agents.product_agent as pa
import app.agents.router as router
import app.main as main
from app.agents.answers import yes_or_no
from app.agents.router import RouteDecision


@pytest.mark.parametrize(
    "message,answer",
    [
        ("yes", True), ("Yes!", True), ("yes please", True), ("haan", True), ("ok", True), ("go ahead", True),
        ("no", False), ("No, keep it", False), ("hmm actually no, keep it", False), ("nahi", False),
        ("which mouse?", None), ("yes but which one is cheaper", None), ("cancel ORD-2005", None), ("", None),
    ],
)  # fmt: skip
def test_typed_answers_come_from_a_closed_list(message, answer):
    assert yes_or_no(message) is answer


# ── The cancel pause, answered by typing ───────────────────────────────────────


class FakeGraph:
    """Stands in for the router graph: a paused cancel question, and records what main.py sends it."""

    def __init__(self, paused=True):
        self.paused = paused
        self.inputs = []

    def get_state(self, thread):
        value = {"type": "confirm_cancel", "order_id": "ORD-2005", "question": "Cancel it?"}
        return SimpleNamespace(interrupts=[SimpleNamespace(value=value)] if self.paused else [])

    def invoke(self, graph_input, config):
        self.inputs.append(graph_input)
        if isinstance(graph_input, Command):
            return {"final_response": "Order **ORD-2005** has been cancelled."}
        return {"final_response": "Here are your orders."}


def _session(client, user):
    with patch("app.main.router_graph", FakeGraph(paused=False)):
        return client.post("/chat", json={"message": "hi"}, headers={"x-user-id": user}).json()["session_id"]


def _say(client, session_id, message, user="demo-user-1"):
    return client.post("/chat", json={"message": message, "session_id": session_id}, headers={"x-user-id": user})


def test_a_typed_yes_is_the_buttons_answer(client):
    session_id = _session(client, "demo-user-1")
    fake = FakeGraph()
    with patch("app.main.router_graph", fake):
        r = _say(client, session_id, "yes")
    assert isinstance(fake.inputs[0], Command)
    assert fake.inputs[0].resume == {"confirm": True, "user_id": "demo-user-1"}
    assert "has been cancelled" in r.json()["response"]


def test_a_typed_answer_goes_through_the_owner_check(client):
    session_id = _session(client, "demo-user-1")
    fake = FakeGraph()
    with patch("app.main.router_graph", fake):
        r = _say(client, session_id, "yes", user="test-user-99")
    assert r.status_code == 403 and not fake.inputs


def test_anything_else_is_a_new_message_and_says_the_question_was_dropped(client):
    session_id = _session(client, "demo-user-1")
    fake = FakeGraph()
    with patch("app.main.router_graph", fake):
        r = _say(client, session_id, "which mouse?")
    assert not isinstance(fake.inputs[0], Command) and fake.inputs[0]["user_message"] == "which mouse?"
    assert r.json()["response"] == (
        "Here are your orders.\n\nI haven't cancelled **ORD-2005**. Say \"cancel ORD-2005\" if you still want to."
    )


def test_dropped_note_only_for_a_cancel():
    assert main.dropped_note(None) == "" and main.dropped_note({"type": "other"}) == ""


# ── An offer waits for its answer ──────────────────────────────────────────────

THREAD = {"configurable": {"thread_id": "offer-test"}}
OFFER = {"kind": "offer", "product": "laptop bag", "question": "Would you like to see our laptop bag range instead?"}


@pytest.fixture
def graph():
    return router.build_router_graph(InMemorySaver())


def _with_offer(graph):
    graph.update_state(THREAD, {"waiting": OFFER, "preferences": {**pa.EMPTY_PREFERENCES, "product": "headphones"}})


def test_yes_to_an_offer_searches_for_it_without_the_router_model(graph):
    _with_offer(graph)
    with patch.object(router, "call_llm") as llm, patch.object(pa, "call_llm") as extraction, patch.object(
        pa, "apply_filter_edit", wraps=pa.apply_filter_edit
    ):
        try:
            graph.invoke(router.new_turn("yes", "judge-user-1", "s1", []), THREAD)
        except Exception:
            pass  # the search itself needs a database; what matters is the state it was given
    llm.assert_not_called()
    extraction.assert_not_called()
    values = graph.get_state(THREAD).values
    assert values["filter_edit"] == {"field": "offer", "value": "laptop bag"}
    assert values["waiting"] is None


def test_an_accepted_offer_is_a_new_search_for_that_product():
    state = {"preferences": {**pa.EMPTY_PREFERENCES, "product": "laptop", "max_price": 60000}}
    out = pa.apply_filter_edit({**state, "filter_edit": {"field": "offer", "value": "laptop bag"}})
    assert out["preferences"] == {**pa.EMPTY_PREFERENCES, "product": "laptop bag"} and out["waiting"] is None


def test_no_to_an_offer(graph):
    _with_offer(graph)
    with patch.object(router, "call_llm") as llm:
        out = graph.invoke(router.new_turn("no thanks", "judge-user-1", "s1", []), THREAD)
    llm.assert_not_called()
    assert out["final_response"] == "Okay. What else can I help you find?" and out["waiting"] is None


def test_any_other_message_drops_the_offer(graph):
    _with_offer(graph)
    with patch.object(router, "call_llm", return_value=RouteDecision(intent="unclear")):
        out = graph.invoke(router.new_turn("hello", "judge-user-1", "s1", []), THREAD)
    assert out["waiting"] is None and out["final_response"] == router.GREETING_REPLY


def test_the_refusal_saves_the_offer_and_no_filters(yaml_catalog):
    out = pa.respond_unavailable({"not_carried": {"item": "laptop", "suggestion": "laptop bag"}})
    assert out["waiting"]["product"] == "laptop bag" and out["final_response"].endswith("range instead?")
    state = {"preferences": {**pa.EMPTY_PREFERENCES, "product": "headphones", "max_price": 3000}}
    with patch.object(pa, "call_llm", return_value=pa.ProductSearch(product="laptop", max_price=60000)):
        extracted = pa.extract_preferences({**state, "user_message": "I need a laptop for coding around 60k"})
    assert extracted["not_carried"]["item"] == "laptop"
    assert extracted["preferences"]["product"] == "headphones" and extracted["preferences"]["max_price"] == 3000


# ── A new kind of product starts a new search ──────────────────────────────────


def test_code_sees_the_product_change_the_model_missed(yaml_catalog):
    previous = {"product": "laptop bag", "max_price": 60000}
    assert pa.switch_product({"product": "laptop bag"}, "do you sell kettles", previous)["product"] == "kettle"
    assert pa.switch_product({"product": "laptop bag"}, "cheaper ones", previous)["product"] == "laptop bag"


def test_a_copied_filter_is_dropped_unless_restated(yaml_catalog):
    previous = {
        "product": "smartwatch",
        "max_price": 3000,
        "brand": "Sony",
        "min_rating": 4.0,
        "features": ["bluetooth"],
    }
    copied = {"product": "kettle", "max_price": 3000, "brand": "Sony", "min_rating": 4.0, "features": ["bluetooth"]}
    out = pa.restated_for_new_product(copied, "do you sell kettles", previous)
    assert (out["max_price"], out["brand"], out["min_rating"], out["features"]) == (None, None, None, [])
    kept = pa.restated_for_new_product(copied, "sony kettle under 3000 rated 4+ with bluetooth", previous)
    assert (kept["max_price"], kept["brand"], kept["min_rating"], kept["features"]) == (
        3000,
        "Sony",
        4.0,
        ["bluetooth"],
    )
    same = {"product": "smartwatch", "max_price": 2000}
    assert pa.restated_for_new_product(same, "cheaper", previous) == same  # the same product: a refinement


# ── Reopening a chat redraws what was shown ────────────────────────────────────


def test_history_keeps_cards_chips_orders_and_the_waiting_question(client):
    result = {
        "final_response": "Here's what I found:",
        "ranked_products": [{"product_id": "P1", "title": "Kettle", "price": 999}],
        "active_filters": [{"field": "product", "label": "kettle", "removable": False}],
        "listed_orders": [{"order_id": "ORD-2005", "product_name": "Mouse", "status": "processing"}],
    }
    fake = FakeGraph(paused=False)
    fake.invoke = lambda graph_input, config: result
    with patch("app.main.router_graph", fake):
        session_id = client.post("/chat", json={"message": "kettles"}, headers={"x-user-id": "demo-user-1"}).json()[
            "session_id"
        ]
    with patch("app.main.router_graph", FakeGraph(paused=True)):
        history = client.get(f"/messages/{session_id}", headers={"x-user-id": "demo-user-1"}).json()
    reply = history["messages"][-1]
    assert reply["parts"]["products"][0]["product_id"] == "P1"
    assert reply["parts"]["active_filters"][0]["label"] == "kettle"
    assert reply["parts"]["orders"][0]["order_id"] == "ORD-2005"
    assert history["messages"][0]["parts"] is None  # the shopper's own message
    assert history["waiting"]["order_id"] == "ORD-2005"


def test_a_new_value_is_the_shoppers_own_even_misspelt(yaml_catalog):
    previous = {"product": "mouse", "brand": "Logitech"}
    out = pa.restated_for_new_product({"product": "tv", "brand": "Samsung"}, "samsng tv", previous)
    assert out["brand"] == "Samsung"
