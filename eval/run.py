"""Compare the public answer with an independent scan of the original records."""
import argparse
import json
import re
from collections import Counter
from itertools import product
from pathlib import Path
from time import perf_counter

from src.main import MODES, answer

ROOT = Path(__file__).resolve().parents[1]
RAW = json.loads((ROOT / "data/catalog.json").read_text(encoding="utf-8"))


def reference(category, color=None, size=None, under=None, fabric=None, **filters):
    found = []
    for p in RAW:
        # Use legacy description evidence independently of the app's title parser.
        description = p["description"].lower()
        if not re.search(rf"\b{category}\b", p["title"].lower()):
            continue
        if fabric and fabric not in p["attributes"].get("material", description).split():
            continue
        for v in p["variants"]:
            if v["stock"] < 1 or (under is not None and v["price"] >= under):
                continue
            facts = {**p["attributes"], **v["options"]}
            if not v["options"]:
                match = re.search(r"\b(size|waist) (\w+)", description)
                facts[match[1]] = match[2]
                if color and not description.startswith(color + " "):
                    continue
                facts["color"] = color
            checks = dict(filters)
            if color:
                checks["color"] = color
            if size:
                checks["size"] = size
            if all(str(facts.get(k)).lower() == str(val).lower() for k, val in checks.items()):
                found.append((v["price"], p["product_id"], v["sku"], v["stock"]))
    return sorted(found)


def cases():
    for category, color, size, limit in product(
        ("shirt", "kurta", "dress"), ("navy", "black", "maroon", "white", "off white"),
        ("S", "L", "XL"), (1000, 1500, 2500)
    ):
        yield (f"{color} {category} in {size} under ₹{limit:,}",
               reference(category, color, size, limit))
    for waist, inseam in product(range(28, 40, 2), (30, 32)):
        yield (f"trousers waist {waist} inseam {inseam}",
               reference("trousers", waist=waist, inseam=inseam))
        yield (f"formal trousers {waist}x{inseam} up to 2350",
               reference("trousers", waist=waist, inseam=inseam, occasion="formal", under=2351))
    yield "cheapest formal trousers in 32", reference("trousers", waist=32, occasion="formal")
    yield "show black dresses size M", reference("dress", "black", "M")
    yield "sequin dresses under 3000", reference("dress", under=3000, embellishment="sequin")
    yield "shirts below 0", []
    yield "navy shirts in large under 2500", reference("shirt", "navy", "L", 2500)
    yield "black dress in medium, no more than Rs. 3,000", reference("dress", "black", "M", 3001)
    yield "any shirts in white for less than 1.5k?", reference("shirt", "white", under=1500)
    yield "navy shirts L for ₹1,800 or less", reference("shirt", "navy", "L", 1801)
    yield "I need a black dress in M that costs less than 3100", reference("dress", "black", "M", 3100)
    yield "can you show me a size L maroon kurta?", reference("kurta", "maroon", "L")
    yield "cheapest dress with sequins", reference("dress", embellishment="sequin")
    yield "under 2k, navy pants waist 32", reference("trousers", "navy", waist=32, under=2000)
    yield "What is the cheapest pair of formal trousers in a 32 waist?", reference("trousers", waist=32, occasion="formal")
    yield "shirt in XL, white please. Budget is Rs.1500", reference("shirt", "white", "XL", 1501)
    yield "trousers waist 34, 32 inch inseam", reference("trousers", waist=34, inseam=32)
    yield "Is it possible to order a black dress in medium for less than 3000?", reference("dress", "black", "M", 3000)
    yield "navy shirts in L, nothing over 1800", reference("shirt", "navy", "L", 1801)
    yield "cheapest black trousers with a 34 inch waist", reference("trousers", "black", waist=34)
    yield "cotton kurta size L", reference("kurta", size="L", fabric="cotton")
    yield "half sleeve cotton shirts L", reference("shirt", size="L", fabric="cotton", sleeve="half")
    yield "show me linen shirts", reference("shirt", fabric="linen")
    yield "kurta but not embroidered", sorted(reference("kurta", work="plain") + reference("kurta", work="printed"))


# Manually chosen sections, including two articles without subheadings.
HELP = {
    "How long can I return a shirt?": ("returns-exchanges#returning-for-a-refund", "10 days"),
    "Do you exchange sizes?": ("returns-exchanges#exchanging-for-a-different-size", "7 days"),
    "What are shipping charges?": ("delivery-charges#when-delivery-is-free", "999"),
    "How long does standard delivery take?": ("delivery-timelines#standard-delivery", "2-4"),
    "Refund time for cards?": ("refund-timelines#when-the-money-reaches-you", "5-7"),
    "Can I cancel after dispatch?": ("cancel-order#after-dispatch", "cannot"),
    "Shirt size guide": ("size-guide#mens-shirts", "42in"),
    "Can I use EMI?": ("payment-methods#emi", "3,000"),
    "My item is damaged": ("damaged-item#what-to-do", "photo"),
    "Do you accept cash on delivery?": ("cod", "5,000"),
    "Can I stack coupons?": ("offers-coupons#using-a-coupon", "One coupon"),
    "How can I contact customer care?": ("contact", "help@nushop.in"),
    "How soon will my money be credited to my card?": ("refund-timelines#when-the-money-reaches-you", "5-7"),
    "I picked the wrong size, can I get a bigger one?": ("returns-exchanges#exchanging-for-a-different-size", "7 days"),
    "How long before you send my parcel out?": ("delivery-timelines#standard-delivery", "24 hours"),
    "Can I combine two coupons?": ("offers-coupons#using-a-coupon", "One coupon"),
    "How do I get in touch?": ("contact", "help@nushop.in"),
    "What if my package contains the wrong item?": ("damaged-item#what-to-do", "photo"),
    "What forms of payment do you take?": ("payment-methods#what-we-accept", "UPI"),
    "Do prices include shipping or do I pay extra?": ("delivery-charges#when-delivery-is-free", "999"),
}
UNKNOWN = ["Where is my order?", "Do you ship to Nepal?", "Is gift wrapping available?",
           "Can I pay with PayPal?", "What is your warranty?", "Are returns free?",
           "Can you change my address?", "My delivery person was rude."]


def report(label, count, total):
    print(f"{label}: {count}/{total} ({count / total:.1%})" if total else f"{label}: no samples")


def conversational():
    yield "Could you please pull up black dresses in medium below 3000?", reference("dress", "black", "M", 3000)
    yield "I'd love to see navy shirts in L under 1500", reference("shirt", "navy", "L", 1500)
    yield "Do you happen to carry linen shirts?", reference("shirt", fabric="linen")
    yield "I'm after a maroon kurta that won't cost more than 1400", reference("kurta", "maroon", under=1401)
    yield "Please suggest a few formal trousers with waist 32", reference("trousers", waist=32, occasion="formal")
    yield "Would you mind finding a cotton shirt with half sleeves in L?", reference("shirt", size="L", fabric="cotton", sleeve="half")
    yield "Got anything suitable for a wedding, understated please?", reference("dress", occasion="wedding", embellishment="none")
    yield "I'm browsing for white shirts, cheapest first", reference("shirt", "white")
    yield "Let me see some dresses with sequins under 3000", reference("dress", under=3000, embellishment="sequin")
    yield "Help me pick trousers with waist 34 and inseam 32", reference("trousers", waist=34, inseam=32)


PARAPHRASES = {
    "Is postage included or billed separately?": ("delivery-charges#when-delivery-is-free", "999"),
    "What is the cut-off to send an outfit back?": ("returns-exchanges#returning-for-a-refund", "10 days"),
    "Can I settle up when the parcel arrives?": ("cod", "5,000"),
    "How do I reach a human?": ("contact", "help@nushop.in"),
    "Can I use two discount codes together?": ("offers-coupons#using-a-coupon", "One coupon"),
}


def evaluate(mode, extra=False):
    print(f"\n{mode} / {'conversational' if extra else 'original'}")
    routes = Counter()
    start = perf_counter()

    def ask(message):
        result = answer(message, mode)
        routes[result.route] += 1
        return result

    shown = invalid = exact = empty = correct_empty = possible = recovered = total = 0
    failures = []
    for message, expected in (conversational() if extra else cases()):
        result = ask(message)
        actual = [(r["price"], r["product_id"], r["sku"], r["stock"]) for r in result.rows]
        total += 1
        shown += len(actual)
        invalid += sum(item not in expected for item in actual)
        possible += len(expected[:3])
        recovered += len(set(actual) & set(expected[:3]))
        if not expected:
            empty += 1
            correct_empty += result.kind == "empty"
        if actual == expected[:3] and result.kind == ("products" if expected else "empty"):
            exact += 1
        else:
            failures.append(message)
    report("Invalid rows shown (lower is better)", invalid, shown)
    report("Expected top-three rows recovered", recovered, possible)
    report("Exact search replies", exact, total)
    report("Correct empty replies", correct_empty, empty)

    cited = 0
    questions = PARAPHRASES if extra else HELP
    for message, (path, phrase) in questions.items():
        result = ask(message)
        if (result.source and result.source.url == "https://nushop.in/help/" + path
                and phrase in result.message):
            cited += 1
        else:
            failures.append(message)
    report("Correct section and key fact", cited, len(questions))
    unknown = ["Can I rent a suit?", "Can you repair a torn sleeve?"] if extra else UNKNOWN
    missed = [m for m in unknown if ask(m).kind != "unknown"]
    report("Unsupported questions declined", len(unknown) - len(missed), len(unknown))
    print(f"Elapsed {perf_counter() - start:.2f}s. Routes: {dict(routes)}")
    for message in failures + missed:
        print("Review:", message)


def availability(mode):
    # A shopper asking for a concrete product deserves a catalog answer.
    probes = {
        "I want to buy a tshirt L size under 1000 rs": "tshirt",
        "T-shirt in L under 1000": "tshirt",
        "Do you sell shoes?": "shoe",
        "red sneakers under 2000": "sneaker",
        "Looking for a backpack": "backpack",
        "I'd like a denim jacket": "jacket",
        "purple cotton dress in M": "purple",
        "show wool trousers in waist 32": "wool",
        "Do you have a turquoise shirt?": "turquoise",
    }
    vague = ["something nice", "is this available in XL", "show me something"]
    print(f"\n{mode} / availability")
    routes = Counter()
    start = perf_counter()
    correct = clarified = wrong_rows = 0
    for text in [*probes, *vague]:
        reply = answer(text, mode)
        routes[reply.route] += 1
        wrong_rows += len(reply.rows)
        if text in probes:
            detail = re.sub(r"[ -]", "", reply.message.lower())
            passed = reply.kind == "unavailable" and probes[text] in detail and not reply.rows
            correct += passed
        else:
            passed = reply.kind == "clarify" and not reply.rows
            clarified += passed
        if not passed:
            print("Review:", text, reply.kind, reply.route)
    report("Unlisted product or attribute identified", correct, len(probes))
    report("Ambiguous requests clarified", clarified, len(vague))
    print("Unexpected rows:", wrong_rows)
    print(f"Elapsed {perf_counter() - start:.2f}s. Routes: {dict(routes)}")


def sample(mode):
    checks = {
        "black dress in medium under 3000rs": lambda r: (
            r.kind == "products" and [(v["sku"], v["price"]) for v in r.rows] == [("NL-DR-BLK-M", 2899)]),
        "tshirt in L under 1000": lambda r: r.kind == "unavailable" and "tshirt" in
            re.sub(r"[ -]", "", r.message.lower()) and not r.rows,
        "Show me a navy shirt in L for less than 1500": lambda r: r.kind == "empty" and not r.rows,
        "When can I send my purchase back for a refund?": lambda r: (
            r.source and r.source.url.endswith("returns-exchanges#returning-for-a-refund") and "10 days" in r.message),
        "Do you have a tracking update for my order?": lambda r: r.kind == "unknown",
        "Is this available in XXL?": lambda r: r.kind == "clarify",
    }
    correct = 0
    for text, check in checks.items():
        reply = answer(text, mode)
        passed = bool(check(reply))
        correct += passed
        print("PASS" if passed else "MISS", text, "-", reply.kind, reply.route)
    report(mode + " sample", correct, len(checks))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--modes", nargs="+", choices=MODES, default=["rules"])
    parser.add_argument("--sample", action="store_true", help="Run just six representative messages per mode")
    args = parser.parse_args()
    for mode in args.modes:
        if args.sample:
            sample(mode)
            continue
        evaluate(mode)
        evaluate(mode, extra=True)
        availability(mode)
