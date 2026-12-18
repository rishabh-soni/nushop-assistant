# Design decisions

## What counts as a match

A result is one purchasable variant. All filters must hold together and stock must be positive. Three SKU strings occur on two products each, with different prices, so identity is (product ID, SKU). I show the first five variants ordered by selling price, then product ID and SKU. Streamlit keeps the last answer in session state so expanding the list requires no new search or model call. Two sizes of the same style can appear. A strict “under ₹1,500” excludes ₹1,500. “Up to” includes it. Amounts are whole rupees. Missing limits are different from zero.

A trouser number means waist in inches unless marked as inseam. Colours are literal, so off white and white differ. Cotton includes cotton blends and cotton silk. “Not expensive” affects ordering without inventing a ceiling. For “wedding, not too flashy” I require a wedding tag and explicit plain work or no embellishment. That narrow interpretation is visible in the reply. “This in XL” needs a product reference, so I ask for one. Each message stands alone.

## How a message flows

1. The CLI and Streamlit form share one entry point. After a length check, GPT-4.1 reads the raw message and proposes a search, policy topic, clarification or unsupported intent. Pydantic checks the structure. The prompt describes topic boundaries. Catalog rows and policy text stay local.
2. For search, Python builds a query from the proposed fields. It independently checks literal constraints against the shopper's words. When the amount agrees but the comparison is wrong, the explicit boundary wins and the correction is visible. Missing known filters or changed amounts trigger the offline fallback. If unexplained words remain after checking the model’s fields and conversational wording, I ask for clarification before showing products.
3. The catalog decides which variants qualify. For an unlisted compound category, the assistant can offer a clearly labelled change to a related category if the remaining filters still match. The alternative never appears among exact results.
4. For policies, the model selects a topic. It maps directly to a current section, avoiding a second interpretation by the offline keyword parser. Personal tracking requests are outside the available data. Clarifications ask the shopper for a complete request.
5. Rules remain an independent baseline. A missing key, timeout, provider error or rejected proposal returns the baseline response with its reason.

## Why these choices

There are 537 rows. A scan is easy to audit, and semantic similarity cannot enforce a budget or prove that the requested size is in stock. Only variant records supply price and stock. For 53 sparse listings I derive missing facts from the regular title layout at load time. I leave the source files intact and keep seller descriptions out of the decision path. Missing evidence fails a filter, including “not embroidered” when decoration is unknown.

There are just 22 current help sections. An explicit topic map and verbatim extracts keep links and facts together. Filtering on current status removes the obsolete 14-day policy. Because the store is fictional, the demo links to a bundled section reader and the CLI creates a local HTML copy. Both retain the supplied URL. I kept retrieval local because a small topic map is easy to inspect and answers need exact citations.

The original rules-first router could decide it understood a query before a model ever saw it. A rewrite step still lost products outside the store vocabulary. I chose GPT-4.1 for structured extraction on every message. Product and attribute names stay open, while policy topics are limited to supported subjects. The extra latency and API usage are real costs. Rules-only mode offers a reproducible comparison and a private offline option.

## Evaluation, trade-offs and failure modes

The full development comparison used **GPT-4.1 mini** to limit API cost. The default app uses **GPT-4.1**, which has no full-suite score. Mini with Python validation passed 237/238 cases (99.58%), up from 229/238 in the earlier run. Rules passed 211/238. The latest mini run cost an estimated $0.1047 with a median latency of 1.57 seconds. The [results](README.md#results) include the breakdown and 38 separate regression tests.

**Price safety.** With mini, all 191 searches matched the expected replies. Python corrected 141 price comparisons. Replaying the original operators would have added four invalid ₹1,000 variants. Inventory masked the other differences. Keeping the check matters because tomorrow’s catalog could have more products exactly at the limit. Rules returned no invalid rows either, but missed 107 of 627 expected variant appearances.

**Knowing when to stop.** After routing topics directly to current sections, policy answers improved from 18/25 to 25/25. Mini correctly declined 9/10 unsupported questions, down from 10/10. For “Can I rent a suit?” mini asked which item the shopper meant. The item was clear. The store’s rental policy was unknown. I would monitor unnecessary clarifications separately from unsupported claims, missed constraints and fallback rates.

The set includes 159 templated searches and was visible during development. A single pass cannot establish performance on unfamiliar wording. Checking leftover words can reject harmless phrasing, while a modifier mistaken for conversational language can still slip through. I prioritised exact matches over conversation memory, personas, Docker, dedicated Hinglish support and typo correction.

## Next two weeks

1. Collect independently written paraphrases and unsupported policy questions. Reserve some for testing before changing the parser.
2. Check catalog shapes and topic links on every data update. Add negative cases for changed headings, missing attributes and misleading descriptions.
3. Compare the current extraction with explicit per-filter evidence spans on the reserved messages. Track budget violations separately from omissions, and measure the extra latency before adopting it.
