import re
from dataclasses import dataclass
from html import escape

from .catalog import DATA


@dataclass(frozen=True)
class Section:
    article: str
    title: str
    heading: str
    url: str
    version: str
    body: str

    def citation(self):
        return f"{self.title} · {self.heading} ({self.article}, v{self.version})"


def sections():
    for file in sorted((DATA / "help_centre").glob("*.md")):
        _, front, body = file.read_text(encoding="utf-8").split("---", 2)
        meta = dict(line.split(": ", 1) for line in front.strip().splitlines())
        if meta["status"] != "current":
            continue
        for part in re.split(r"^## ", body, flags=re.M):
            if not part.strip():
                continue
            heading, _, content = part.partition("\n")
            anchor = re.sub(r"[^\w -]", "", heading.lower()).replace(" ", "-")
            url = meta["url"] + ("#" + anchor if heading else "")
            yield Section(meta["article_id"], meta["title"], heading or "Overview",
                          url, meta["version"], " ".join(content.replace("**", "").split()))


INDEX = {(s.article, s.heading): s for s in sections()}

# The model chooses a topic, never a URL or a policy fact.
TOPICS = {
    "delivery charges": ("HC-001", "When delivery is free"),
    "express delivery": ("HC-001", "Express delivery"),
    "standard delivery": ("HC-002", "Standard delivery"),
    "delays": ("HC-002", "Delays"),
    "refund time": ("HC-003", "When the money reaches you"),
    "refund initiation": ("HC-003", "After we receive the item"),
    "cancel before dispatch": ("HC-004", "Before dispatch"),
    "cancel after dispatch": ("HC-004", "After dispatch"),
    "shirt size guide": ("HC-005", "Men's shirts"),
    "trousers size guide": ("HC-005", "Men's trousers"),
    "dress size guide": ("HC-005", "Women's kurtas and dresses"),
    "payment methods": ("HC-006", "What we accept"),
    "EMI": ("HC-006", "EMI"),
    "damaged item": ("HC-007", "What to do"),
    "damaged item replacement": ("HC-007", "What happens next"),
    "cash on delivery": ("HC-008", "Overview"),
    "coupons": ("HC-010", "Using a coupon"),
    "sale coupons": ("HC-010", "Sale items"),
    "contact": ("HC-011", "Overview"),
    "returns": ("HC-014", "Returning for a refund"),
    "exchange": ("HC-014", "Exchanging for a different size"),
    "start return": ("HC-014", "How to start one"),
    "start exchange": ("HC-014", "How to start one"),
}


def policy_section(topic):
    return INDEX.get(TOPICS.get(topic))


def article_sections(source):
    yield source
    for section in INDEX.values():
        if section.article == source.article and section.heading != source.heading:
            yield section


def offline_link(source, directory=DATA.parent / ".nushop-help"):
    """Generate a local reader for CLI users without a running web server."""
    directory.mkdir(exist_ok=True)
    slug = re.sub(r"[^a-z0-9]+", "-", source.heading.lower()).strip("-")
    path = directory / f"{source.article}-{slug}.html"
    title = escape(f"{source.title} · {source.article} · v{source.version}")
    sections = "".join(f"<h2>{escape(s.heading)}</h2><p>{escape(s.body)}</p>"
                       for s in article_sections(source))
    path.write_text(f'<!doctype html><meta charset="utf-8"><title>{title}</title>'
                    '<style>body{max-width:42rem;margin:3rem auto;padding:1rem;'
                    'font:18px/1.6 system-ui;color:#163e35}h2:first-of-type{color:#087965}</style>'
                    f"<h1>{title}</h1>{sections}", encoding="utf-8")
    return path.resolve().as_uri()


# Independent offline routing uses the same current article index.
ROUTES = [
    (r"(?:replacement|what happens).*(?:damaged|wrong item|claim)|"
     r"(?:damaged|wrong item|claim).*replacement", "damaged item replacement"),
    (r"damaged|broken|wrong item|wrong product|defective", "damaged item"),
    (r"cancel\w*.*(?:after|already|shipped|dispatched)|(?:shipped|dispatched).*cancel\w*",
     "cancel after dispatch"),
    (r"cancel\w*", "cancel before dispatch"),
    (r"(?:start|make|initiate|request|raise|how (?:do|can) i) (?:a )?(?:return|exchange)\w*",
     "start return"),
    (r"exchange\w*|swap sizes?|wrong size|different size|doesn['’]t fit", "exchange"),
    (r"refund\w*.*(?:initiat\w*|quality check)|quality check.*refund\w*", "refund initiation"),
    (r"refund\w*|money (?:back|be credited)|credit.*back to my", "refund time"),
    (r"returns?|returnable|returning|return window", "returns"),
    (r"cod|cash on delivery|pay (?:in )?cash|cash accepted", "cash on delivery"),
    (r"emi", "EMI"),
    (r"payment methods?|payment options?|forms of payment|upi|credit cards?|debit cards?|net banking|how can i pay",
     "payment methods"),
    (r"express (?:shipping|delivery)", "express delivery"),
    (r"(?:free|cost|fees?|charges?).*(?:delivery|shipping)|"
     r"(?:delivery|shipping).*(?:free|cost|fees?|charges?|how much)|how much.*(?:ship|delivery)",
     "delivery charges"),
    (r"delay\w*|tracking updates?|delivery during (?:a )?sale", "delays"),
    (r"delivery (?:time\w*|speed)|shipping time\w*|standard delivery|"
     r"(?:how long|how many days|when).*(?:deliver\w*|ship\w*|arrive|dispatch\w*|get my order|send .* out)",
     "standard delivery"),
    (r"(?:coupon\w*|discount\w*).*(?:sale|marked down)|sale.*coupon\w*", "sale coupons"),
    (r"coupons?|promo code|stack\w*|bank offers?", "coupons"),
    (r"contact|get in touch|customer (?:care|service|support)|phone support|support hours|email support",
     "contact"),
]


def unsupported(text):
    text = text.lower()
    if re.search(r"\b(?:where is|track my|status|rude|international|abroad|ship to|"
                 r"deliver to|warranty|gift|phone number|paypal|change (?:my )?address)\b", text):
        return True
    if re.search(r"\b(?:returns?|exchange\w*|refund\w*)\b", text) and re.search(
            r"\b(?:receipts?|invoices?|proof of purchase|documents?|different (?:card|account))\b", text):
        return True
    if re.search(r"\breturns?\b", text) and re.search(r"\b(free|fees?|costs?|charges?)\b", text):
        return True
    return False


def lookup(text):
    text = text.lower()
    if unsupported(text):
        return None
    if re.search(r"\b(?:size (?:guide|chart)|what size|measurements?|chest|bust|how does .* fit)\b", text):
        if "trouser" in text or "pant" in text:
            topic = "trousers size guide"
        elif "shirt" in text or "chest" in text:
            topic = "shirt size guide"
        elif re.search(r"kurta|dress|bust", text):
            topic = "dress size guide"
        else:
            return None
        return policy_section(topic)
    for pattern, topic in ROUTES:
        if re.search(r"\b(?:" + pattern + r")\b", text):
            return policy_section(topic)
    return None
