import re
from dataclasses import dataclass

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

# Route by topic, then quote the current section without rewriting policy facts.
ROUTES = [
    (r"(?:replacement|what happens).*(?:damaged|wrong item|claim)|"
     r"(?:damaged|wrong item|claim).*replacement", "007", "What happens next"),
    (r"damaged|broken|wrong item|wrong product|defective", "007", "What to do"),
    (r"cancel\w*.*(?:after|already|shipped|dispatched)|(?:shipped|dispatched).*cancel\w*",
     "004", "After dispatch"),
    (r"cancel\w*", "004", "Before dispatch"),
    (r"(?:start|make|initiate|request|raise|how (?:do|can) i) (?:a )?(?:return|exchange)\w*",
     "014", "How to start one"),
    (r"exchange\w*|swap sizes?|wrong size|different size|doesn['’]t fit", "014", "Exchanging for a different size"),
    (r"refund\w*.*(?:initiat\w*|quality check)|quality check.*refund\w*", "003", "After we receive the item"),
    (r"refund\w*|money (?:back|be credited)|credit.*back to my", "003", "When the money reaches you"),
    (r"returns?|returnable|returning|return window", "014", "Returning for a refund"),
    (r"cod|cash on delivery|pay (?:in )?cash|cash accepted", "008", "Overview"),
    (r"emi", "006", "EMI"),
    (r"payment methods?|payment options?|forms of payment|upi|credit cards?|debit cards?|net banking|how can i pay",
     "006", "What we accept"),
    (r"express (?:shipping|delivery)", "001", "Express delivery"),
    (r"(?:free|cost|fees?|charges?).*(?:delivery|shipping)|"
     r"(?:delivery|shipping).*(?:free|cost|fees?|charges?|how much)|how much.*(?:ship|delivery)",
     "001", "When delivery is free"),
    (r"delay\w*|tracking updates?|delivery during (?:a )?sale", "002", "Delays"),
    (r"delivery (?:time\w*|speed)|shipping time\w*|standard delivery|"
     r"(?:how long|how many days|when).*(?:deliver\w*|ship\w*|arrive|dispatch\w*|get my order|send .* out)",
     "002", "Standard delivery"),
    (r"(?:coupon\w*|discount\w*).*(?:sale|marked down)|sale.*coupon\w*", "010", "Sale items"),
    (r"coupons?|promo code|stack\w*|bank offers?", "010", "Using a coupon"),
    (r"contact|get in touch|customer (?:care|service|support)|phone support|support hours|email support",
     "011", "Overview"),
]


def unsupported(text):
    text = text.lower()
    if re.search(r"\b(?:where is|track my|status|rude|international|abroad|ship to|"
                 r"deliver to|warranty|gift|phone number|paypal|change (?:my )?address)\b", text):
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
            heading = "Men's trousers"
        elif "shirt" in text or "chest" in text:
            heading = "Men's shirts"
        elif re.search(r"kurta|dress|bust", text):
            heading = "Women's kurtas and dresses"
        else:
            return None
        return INDEX.get(("HC-005", heading))
    for pattern, number, heading in ROUTES:
        if re.search(r"\b(?:" + pattern + r")\b", text):
            return INDEX.get(("HC-" + number, heading))
    return None
