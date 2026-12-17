import argparse
import re
import sys
from dataclasses import dataclass, field, replace

from .catalog import CATEGORIES, search
from .help import Section, lookup, offline_link, policy_section, unsupported
from .model import ModelError, propose, validate_search
from .query import parse

MODES = ("openai", "rules")
PREVIEW_SIZE = 5


@dataclass
class Answer:
    kind: str
    message: str
    rows: list = field(default_factory=list)
    source: Section | None = None
    route: str = "rules"


def answer(text, mode="openai"):
    text = text.strip()
    if not text or len(text) > 400:
        return Answer("clarify", "Please enter one question of up to 400 characters.", route="input")
    if mode == "rules":
        return baseline(text)
    if mode != "openai":
        raise ValueError("Unsupported interpretation mode")
    try:
        intent = propose(text)
        result = fulfill(text, intent)
        if result:
            if result.route == "rules":
                result.route = "openai"
            return result
        reason = "unverified interpretation"
    except ModelError as error:
        reason = str(error)
    fallback = baseline(text)
    fallback.route = f"rules ({reason})"
    return fallback


def fulfill(text, intent):
    if intent.intent == "clarify":
        return Answer("clarify", "Which item do you mean? Please include the product and filters in one message.")
    if intent.intent == "unknown" or unsupported(text):
        return unknown_reply(text)
    if intent.intent == "policy":
        section = policy_section(intent.topic)
        if section:
            return Answer("help", section.body, source=section)
        return unknown_reply(text)
    query = validate_search(text, intent)
    if query is None:
        return None
    reply = shopping_reply(text, query)
    if query.comparison_corrected:
        reply.route = "openai (comparison corrected)"
    return reply


def baseline(text):
    source = lookup(text)
    if source:
        return Answer("help", source.body, source=source)
    if re.search(r"\b(?:is (?:this|that one|it) available|do you have this)\b", text.lower()):
        return Answer("clarify", "Which item do you mean? Include the product and size in one message.")
    return shopping_reply(text, parse(text))


def unknown_reply(text):
    message = "I couldn't verify that from the catalog or current help articles."
    if re.search(r"\b(order|refund|tracking)\b", text.lower()):
        message += " I can't access individual orders."
    return Answer("unknown", message)


def shopping_reply(text, q):
    if q.missing_category:
        category = q.missing_category
        message = f"{q.summary()}\nI couldn't find “{category}” in this catalog."
        # A related category is an explicit offer, never part of the results.
        for name in CATEGORIES.values():
            compact = re.sub(r"[\s-]", "", category).removesuffix("s")
            if compact.endswith(name.removesuffix("s")) and not (q.missing_attributes or q.unknown):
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
        return unknown_reply(text)
    if not (q.include or q.options or q.minimum is not None or q.maximum is not None):
        return Answer("clarify", "What are you looking for? Try a product, colour or size.")
    rows = search(q)
    if not rows:
        return Answer("empty", f"{q.summary()}\nNo in-stock variant matches all these filters.")
    return Answer("products", q.summary(), rows)


def options(row):
    facts = row["facts"]
    return " · ".join(f"{k} {facts[k].upper()}" for k in ("color", "size", "waist", "inseam") if k in facts)


def display(result, show_all=False):
    print(f"{result.kind.upper()} [{result.route}]", result.message, sep="\n")
    visible = result.rows if show_all else result.rows[:PREVIEW_SIZE]
    if visible:
        print(f"Showing {len(visible)} of {len(result.rows)} matches.")
    for r in visible:
        print(f"{r['title']} | {options(r)} | ₹{r['price']:,} | stock {r['stock']} "
              f"| {r['product_id']} / {r['sku']}")
    if result.source:
        print(result.source.citation())
        try:
            print("Read the cited section:", offline_link(result.source))
        except OSError:
            print("Could not write a local article. See the bundled data/help_centre folder.")
        print("Original URL:", result.source.url)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=MODES, default="openai")
    parser.add_argument("--all", action="store_true", help="Print every matching variant")
    parser.add_argument("message", nargs="?")
    args = parser.parse_args()
    if args.message is not None:
        display(answer(args.message, args.mode), args.all)
    else:
        for line in sys.stdin:
            if line.strip() and not line.startswith("#"):
                display(answer(line.removeprefix("chain:"), args.mode), args.all)
                print()
