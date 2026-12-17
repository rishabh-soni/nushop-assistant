import argparse
import re
import sys
from dataclasses import dataclass, field, replace

from .catalog import CATEGORIES, search
from .help import Section, lookup
from .query import parse

MODES = ("rules", "openai", "local")


@dataclass
class Answer:
    kind: str
    message: str
    rows: list = field(default_factory=list)
    source: Section | None = None
    route: str = "rules"


def answer(text, mode="rules"):
    text = text.strip()
    if not text or len(text) > 400:
        return Answer("clarify", "Please enter one question of up to 400 characters.")
    source = lookup(text)
    if source:
        return Answer("help", source.body, source=source)
    if re.search(r"\b(?:is (?:this|that one|it) available|do you have this)\b", text.lower()):
        return Answer("clarify", "Which item do you mean? Include the product and size in one message.")
    hybrid = mode in ("openai", "local")
    q = parse(text, normalize_currency=not hybrid)
    route = "rules"
    if q.unknown and hybrid:
        from .model import resolve
        proposal, route = resolve(text, q, mode)
        if isinstance(proposal, Section):
            return Answer("help", proposal.body, source=proposal, route=route)
        q = proposal or parse(text)
    result = shopping_reply(text, q)
    result.route = route
    return result


def shopping_reply(text, q):
    if q.missing_category:
        category = q.missing_category
        message = f"{q.summary()}\nI couldn't find “{category}” in this catalog."
        # A related category is an explicit offer, never part of the results.
        for name in CATEGORIES.values():
            compact = re.sub(r"[\s-]", "", category).removesuffix("s")
            if compact.endswith(name.removesuffix("s")) and not q.missing_attributes:
                alternative = replace(q, missing_category=None, include=q.include | {name})
                rows = search(alternative)
                if rows:
                    price = rows[0]["price"]
                    message += (f" Would you like to switch to the {name} category? "
                                f"Keeping the other filters, prices start at ₹{price:,}.")
                break
        return Answer("unavailable", message)
    if q.missing_attributes:
        return Answer("unavailable", q.summary() + "\nI couldn't verify a catalog match for "
                      + ", ".join(q.missing_attributes) + ".")
    if q.unknown:
        if q.include or q.options:
            return Answer("clarify", q.summary() + "\nI couldn't verify these terms: " + ", ".join(q.unknown)
                          + ". Could you rephrase your search?")
        message = "I couldn't verify that from the catalog or current help articles."
        if re.search(r"\b(order|refund|tracking)\b", text.lower()):
            message += " I can't access individual orders."
        return Answer("unknown", message)
    if not (q.include or q.options or q.minimum is not None or q.maximum is not None):
        return Answer("clarify", "What are you looking for? Try a product, colour or size.")
    rows = search(q)
    if not rows:
        return Answer("empty", f"{q.summary()}\nNo in-stock variant matches all these filters.")
    return Answer("products", f"{q.summary()}\nShowing {min(3, len(rows))} of {len(rows)} matches.", rows[:3])


def options(row):
    facts = row["facts"]
    return " · ".join(f"{k} {facts[k].upper()}" for k in ("color", "size", "waist", "inseam") if k in facts)


def display(result):
    print(f"{result.kind.upper()} [{result.route}]", result.message, sep="\n")
    for r in result.rows:
        print(f"{r['title']} | {options(r)} | ₹{r['price']:,} | stock {r['stock']} "
              f"| {r['product_id']} / {r['sku']}")
    if result.source:
        print(result.source.citation(), result.source.url, sep="\n")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=MODES, default="rules")
    parser.add_argument("message", nargs="?")
    args = parser.parse_args()
    if args.message is not None:
        display(answer(args.message, args.mode))
    else:
        for line in sys.stdin:
            if line.strip() and not line.startswith("#"):
                display(answer(line.removeprefix("chain:"), args.mode))
                print()
