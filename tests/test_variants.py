"""Variant groups: one card per product, with its other colours named (Phase 6, cause 5)."""

from app.catalog.variants import colour_of, one_per_group, variant_key


def test_titles_that_differ_only_in_colour_share_a_key():
    a = variant_key(7, 3, 'Fire-Boltt Ninja 3 Smartwatch 1.69" Green')
    assert a == variant_key(7, 3, 'Fire-Boltt Ninja 3 Smartwatch 1.69" Black')
    assert a != variant_key(8, 3, 'Fire-Boltt Ninja 3 Smartwatch 1.69" Green')  # another brand
    assert variant_key(1, 1, "LG 32-inch TV") != variant_key(1, 1, "LG 43-inch TV")


def test_colour_of():
    assert colour_of("AmazonBasics Lightning Cable 6 ft Rose Gold") == "rose gold"
    assert colour_of("Philips Steam Iron") is None


def _p(pid, group, title, brand="Fire-Boltt", tier=0):
    return {"product_id": pid, "variant_group": group, "title": title, "brand": brand, "llm_tier": tier}


def test_one_card_per_group_names_the_other_colours():
    ranked = [_p("A", 1, "Ninja 3 Green"), _p("B", 1, "Ninja 3 Black"), _p("C", 2, "Phoenix")]
    candidates = ranked + [_p("D", 1, "Ninja 3 Silver")]
    out = one_per_group(ranked, candidates)
    assert [p["product_id"] for p in out] == ["A", "C"]
    assert out[0]["also_in"] == ["black", "silver"] and "also_in" not in out[1]


def test_exact_duplicates_collapse_without_a_colour():
    ranked = [_p("A", 5, "Phoenix"), _p("B", 5, "Phoenix"), _p("C", 5, "Phoenix")]
    assert [p["product_id"] for p in one_per_group(ranked, [])] == ["A"]


def test_chip_and_search_follow_cards_of_another_kind(yaml_catalog):
    import app.agents.product_agent as pa

    watches = [
        {"product_id": f"W{i}", "title": f"Watch {i}", "brand": "Fire-Boltt", "price": 1499, "rating": 4.2,
         "type": "smartwatch"}
        for i in range(3)
    ]  # fmt: skip
    prefs = {**pa.EMPTY_PREFERENCES, "product": "tv accessory", "brand": "Amazon"}
    out = pa.format_recommendations({"preferences": prefs, "ranked_products": watches})
    assert out["final_response"].startswith("None of these is a tv accessory: the closest matches are all smartwatch.")
    assert out["preferences"] == {**pa.EMPTY_PREFERENCES, "product": "smartwatch"}
    assert out["active_filters"][0]["label"] == "smartwatch"
    tvs = [dict(w, type="tv accessory") for w in watches]
    assert "preferences" not in pa.format_recommendations({"preferences": prefs, "ranked_products": tvs})
