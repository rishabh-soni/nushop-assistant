import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
PRODUCTS = json.loads((DATA / "catalog.json").read_text(encoding="utf-8"))
CATEGORIES = {"shirts": "shirt", "trousers": "trousers", "kurtas": "kurta", "dresses": "dress"}


def details(product):
    title = product["title"].lower()
    category = product["category_path"][-1]
    if not category:
        category = next(c for c, word in CATEGORIES.items() if word in title)
    facts = dict(product["attributes"])
    if not facts:
        # Legacy listings use "Material Category - Colour - Size".
        name, color, size = title.split(" - ")
        facts["color"] = color
        if size.startswith("w"):
            facts["waist"] = int(size[1:])
        else:
            facts["size"] = size
        material = name.removesuffix(" " + CATEGORIES[category.lower()])
        if material.endswith(" straight"):
            facts["cut"] = "straight"
            material = material.removesuffix(" straight")
        facts["material"] = material
    facts["category"] = CATEGORIES[category.lower()]
    facts["gender"] = product["category_path"][0].lower()
    if product["brand"]:
        facts["brand"] = product["brand"].lower()
    return facts


def variants():
    for product in PRODUCTS:
        base = details(product)
        for variant in product["variants"]:
            facts = {**base, **variant["options"]}
            facts = {k: str(v).lower() for k, v in facts.items()}
            yield dict(product_id=product["product_id"], title=product["title"],
                       sku=variant["sku"], price=variant["price"], stock=variant["stock"],
                       facts=facts)


ROWS = list(variants())


def terms(facts):
    result = set(facts.values())
    result.update(facts["material"].split())
    if "lining" in facts:
        result.add("lined" if facts["lining"] == "true" else "unlined")
    if "pockets" in facts:
        result.add(facts["pockets"] + " pockets")
    if facts.get("occasion") == "smart casual":
        result.add("casual")
    return result


def matches(row, query):
    if row["stock"] <= 0:
        return False
    price = row["price"]
    if query.minimum is not None and price < query.minimum:
        return False
    if query.maximum is not None and price > query.maximum:
        return False
    facts = row["facts"]
    if query.simple and facts.get("embellishment", facts.get("work")) not in {"none", "plain"}:
        return False
    if any(facts.get(k) != v for k, v in query.options.items()):
        return False
    tags = terms(facts)
    if not query.include <= tags or query.exclude & tags:
        return False
    # Unknown decoration is not evidence of no embroidery.
    for term in query.exclude:
        if not any(k in facts for k in FIELDS[term]):
            return False
    return True


FIELDS = {}
for row in ROWS:
    for field, value in row["facts"].items():
        if field not in {"size", "waist", "inseam", "lining", "pockets"} and value != "none":
            FIELDS.setdefault(value, set()).add(field)
        if field == "material":
            for part in value.split():
                FIELDS.setdefault(part, set()).add(field)
FIELDS.update(lined={"lining"}, unlined={"lining"})
for n in (2, 4, 5):
    FIELDS[f"{n} pockets"] = {"pockets"}


def search(query):
    if query.unknown or query.missing_category or query.missing_attributes:
        return []
    found = [r for r in ROWS if matches(r, query)]
    return sorted(found, key=lambda r: (r["price"], r["product_id"], r["sku"]))
