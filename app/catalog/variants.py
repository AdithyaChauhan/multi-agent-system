"""Variant groups: the same product in another colour, or listed twice (Phase 6, cause 5).

The catalog has 1,350 products but 1,304 different ones: exact duplicates, and colour variants such as
the Fire-Boltt Ninja 3 in black, green and silver. Products of one brand and type whose titles differ
only in colour words share a group, stored as `products.variant_group` (ADR 0005). Search results show
one card per group ("also in green and silver"). Rerun `assign_variant_groups` after the catalog changes
(`scripts/group_variants.py`).
"""

import re

import sqlalchemy as sa

COLOURS = (
    "black", "white", "silver", "green", "blue", "red", "grey", "gray", "gold", "golden", "pink", "purple",
    "rose", "beige", "brown", "orange", "yellow", "navy", "teal", "maroon", "cream", "ivory", "copper",
)  # fmt: skip
COLOUR = re.compile(rf"\b(?:{'|'.join(COLOURS)})\b", re.IGNORECASE)


def variant_key(brand_id, type_id, title: str) -> str:
    """Brand, type and the title without colour words or punctuation."""
    words = re.sub(r"[^a-z0-9.]+", " ", COLOUR.sub(" ", (title or "").lower())).strip()
    return f"{brand_id}|{type_id}|{words}"


def colour_of(title: str) -> str | None:
    """The colour a title names ("Fire-Boltt Ninja 3 Smartwatch 1.69\" Green" -> "green"), if any."""
    found = [m.group(0).lower() for m in COLOUR.finditer(title or "")]
    return " ".join(dict.fromkeys(found)) or None


def assign_variant_groups(bind) -> int:
    """Set every product's variant_group to the smallest id in its group. Returns the number of groups."""
    rows = bind.execute(sa.text("SELECT id, brand_id, type_id, COALESCE(title, name) FROM products ORDER BY id")).all()
    groups: dict = {}
    for pid, brand_id, type_id, title in rows:
        groups.setdefault(variant_key(brand_id, type_id, title), []).append(pid)
    for members in groups.values():
        bind.execute(
            sa.text("UPDATE products SET variant_group = :g WHERE id = ANY(:ids)"), {"g": members[0], "ids": members}
        )
    return len(groups)


def one_per_group(ranked: list, candidates: list) -> list:
    """The first product of each variant group, in rank order, with the other colours the search found
    ("also_in": ["green", "silver"]). Products without a group are their own group."""
    colours: dict = {}
    for p in [*ranked, *candidates]:
        colour = colour_of(p.get("title") or p.get("name"))
        if colour and colour not in colours.setdefault(p.get("variant_group") or p.get("product_id"), []):
            colours[p.get("variant_group") or p.get("product_id")].append(colour)
    out, seen = [], set()
    for p in ranked:
        group = p.get("variant_group") or p.get("product_id")
        if group in seen:
            continue
        seen.add(group)
        own = colour_of(p.get("title") or p.get("name"))
        others = [c for c in colours.get(group, []) if c != own]
        out.append({**p, "also_in": others} if others else p)
    return out
