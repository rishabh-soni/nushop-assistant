import re
from dataclasses import dataclass, field

from .catalog import FIELDS


@dataclass
class Query:
    include: set = field(default_factory=set)
    exclude: set = field(default_factory=set)
    options: dict = field(default_factory=dict)
    minimum: int | None = None
    maximum: int | None = None
    amounts: dict = field(default_factory=dict)
    comparison_corrected: bool = False
    unknown: list = field(default_factory=list)
    simple: bool = False
    missing_category: str | None = None
    missing_attributes: list = field(default_factory=list)

    def summary(self):
        parts = sorted(self.include) + ["no " + t for t in sorted(self.exclude)]
        if self.missing_category:
            parts.insert(0, self.missing_category)
        parts.extend(self.missing_attributes)
        if self.simple:
            parts.append("plain work or no embellishment")
        parts += [f"{k} {v.upper()}" for k, v in self.options.items()]
        if self.minimum is not None:
            parts.append(f"≥ ₹{self.minimum}")
        if self.maximum is not None:
            parts.append(f"≤ ₹{self.maximum}")
        if not (self.missing_category or self.missing_attributes):
            parts.extend(["in stock", "lowest price first"])
        return " · ".join(parts)


ALIASES = {
    "shirts": "shirt", "trouser": "trousers", "pants": "trousers", "pant": "trousers",
    "dresses": "dress", "kurtas": "kurta", "navy blue": "navy", "off-white": "off white",
    "mens": "men", "womens": "women", "ladies": "women", "checks": "checked",
    "stripes": "striped", "sequins": "sequin", "embroidery": "embroidered",
    "a line": "a-line", "long sleeve": "full", "short sleeve": "half",
    "extra large": "xl", "large": "l", "small": "s", "medium": "m",
    "extra small": "xs", "double extra large": "xxl", "2xl": "xxl",
}
SIZES = {"xs", "s", "m", "l", "xl", "xxl"}
VOCAB = set(FIELDS) | SIZES | set(ALIASES)
TERM = re.compile(r"\b(?:(not|no|without|except|exclude|non) +)?(" +
                  "|".join(map(re.escape, sorted(VOCAB, key=len, reverse=True))) + r")\b")
FILLER = set("""
a an the me i want need am looking for find show get buy some something please can you
do have any of my in on with at by is are available stock only size fit sleeve sleeves
colour color rupees rs inr and but ones one to wear most affordable cheapest cheap price
priced budget lowest first give options products items what your got there list rise length pair
""".split())


def parse(text):
    q = Query()
    text = text.lower()
    text = re.sub(r"(\dk?)\s*(?:rs|inr|rupees?)\b\.?", r"\1 ", text)
    text = re.sub(r"(?<=\d),(?=\d{3}\b)", "", text)
    text = re.sub(r"\bi['’]m\b", "i am", text)
    text = re.sub(r"\b(?:won['’]t|doesn['’]t|mustn['’]t|shouldn['’]t|will not|does not|not) "
                  r"(?:cost |be )?more than\b", "up to", text)
    text = re.sub(r"(?:'|’)s\b", "", text)
    text = re.sub(r"\b(?:rs\.?|inr)\s*(?=\d)|₹", " ", text)
    text = re.sub(r"\b(\d+)\.(\d{1,3})k\b", lambda m: m[1] + m[2].ljust(3, "0"), text)
    text = re.sub(r"\b(\d+)k\b", r"\g<1>000", text)
    text = re.sub(r"-(?=sleeve|fit|rise|length|white|quarter|embroidered)", " ", text)
    text = text.replace("three quarter", "three-quarter").replace("3/4", "three-quarter")
    text = re.sub(r"\bnon ", "not ", text)
    text = text.replace("without any ", "without ").replace("that is ", " ")
    text = re.sub(r"\bnot (?:the )?expensive(?: ones)?\b", "cheap", text)
    if re.search(r"\bnot (?:too )?flashy\b", text):
        q.simple = True
        text = re.sub(r"\bnot (?:too )?flashy\b", " ", text)
    text = re.sub(r"\s+", " ", text)
    text = text.replace("low price", "cheap").replace("low cost", "cheap")
    text = re.sub(r"\b(?:size|waist|inseam|price):", lambda m: m[0][:-1] + " ", text)

    def price(m):
        op, number = m.groups()
        value = int(number)
        if op in {"above", "over", "more than", ">", "at least", ">="}:
            value += op not in {"at least", ">="}
            if q.minimum is None or value > q.minimum:
                q.minimum = value
                q.amounts["minimum"] = int(number)
        else:
            value -= op in {"under", "below", "less than", "<", "cheaper than"}
            if q.maximum is None or value < q.maximum:
                q.maximum = value
                q.amounts["maximum"] = int(number)
        return " "

    text = re.sub(r"\b(?:that |which )?costs? (?=under|below|less than|up to|more than)", "", text)
    text = text.replace("not in ", "not ")
    text = re.sub(r"\b(?:nothing|not|no) (?:over|above)\b", "up to", text)
    text = re.sub(r"\bbetween (\d+) and (\d+)\b", r"at least \1 up to \2", text)
    text = re.sub(r"\b(\d{3,}) *(?:-|to) *(\d{3,})\b", r"at least \1 up to \2", text)
    text = re.sub(r"\b(\d+) (?:or less|max)\b", r"up to \1", text)
    text = re.sub(r"(?<!\w)(under|below|less than|cheaper than|up to|upto|at most|max(?:imum)?|"
                  r"within|no more than|budget(?: of| is)?|above|over|more than|at least|[<>]=?)"
                  r"\s*(\d+)\b(?!\.\d)", price, text)

    def option(key, value):
        if key in q.options and q.options[key] != value:
            q.unknown.append("multiple " + key + " values")
        q.options[key] = value

    def inches(m):
        axis, value = m.groups()
        option("inseam" if axis in {"inseam", "length", "l"} else "waist", value)
        return " "

    text = re.sub(r"\b(\d{2}) (?:inch(?:es)? )?(waist|inseam)\b(?! *\d)", r"\2 \1", text)
    text = re.sub(r'\b(waist|inseam|length|w|l) *(?:size *)?(\d{2})\b(?: *inches| *in\b|")?', inches, text)
    if re.search(r"\b(?:trousers?|pants?)\b", text):
        text = re.sub(r"\b(\d{2}) *[x×] *(\d{2})\b", r"waist \1 inseam \2", text)
        text = re.sub(r"\b(waist|inseam|size|in|) *(\d{2})\b", inches, text)

    def term(m):
        negative, word = m.groups()
        word = ALIASES.get(word, word)
        if word in SIZES:
            if negative:
                q.unknown.append("excluded size")
            option("size", word)
        else:
            (q.exclude if negative else q.include).add(word)
        return " "

    text = TERM.sub(term, text)
    q.unknown.extend(w for w in re.findall(r"\w+", text) if w not in FILLER)
    return q
