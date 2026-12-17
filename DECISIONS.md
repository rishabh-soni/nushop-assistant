# Design decisions

## What counts as a match

A result is one purchasable variant. All filters must hold together and stock must be positive. Three SKU strings occur on two products each, with different prices, so identity is (product ID, SKU). I show up to three results ordered by selling price, then product ID and SKU. Two sizes of the same style can appear. A strict “under ₹1,500” excludes ₹1,500. “Up to” includes it. Amounts are whole rupees. Missing limits are different from zero.

A trouser number means waist in inches unless marked as inseam. Colours are literal, so off white and white differ. Cotton includes cotton blends and cotton silk. “Not expensive” affects ordering without inventing a ceiling. For “wedding, not too flashy” I require a wedding tag and explicit plain work or no embellishment. That narrow interpretation is visible in the reply. “This in XL” needs a product reference, so I ask for one. Each message stands alone.

## How a message flows

1. The CLI and local web page call the same answer function. A help topic routes to a current Markdown section. The reply quotes its contents and carries article, version, section and URL. Articles without a heading use the page itself.
2. The parser extracts product terms, exclusions, dimensions and price bounds. For unresolved wording, hybrid mode can request a short rewrite and an intent. Pydantic checks the shape. Python parses the rewrite again and checks the recognised terms, exclusions, measurements and bounds against the original. A rewrite may suggest understated styling. A policy topic must resolve to a current section. Errors and disagreements keep the baseline answer.
3. Search checks every variant, sorts eligible rows and displays the first three. No match means no results. I chose to avoid suggesting alternatives that would change the shopper's constraints.

## Why these choices

There are 537 rows. A scan is easy to audit, and semantic similarity cannot enforce a budget or prove that the requested size is in stock. Only variant records supply price and stock. For 53 sparse listings I derive missing facts from the regular title layout at load time. I leave the source files intact and keep seller descriptions out of the decision path. Missing evidence fails a filter, including “not embroidered” when decoration is unknown.

There are just 22 current help sections. An explicit topic map and verbatim extracts keep links and facts together. Filtering on current status removes the obsolete 14-day policy. The web demo links to the bundled sections as well as the supplied URLs because the store is fictional. I kept retrieval local because a small topic map is easy to inspect and answers need exact citations.

The baseline missed a dress request because of introductory language and missed a shipping question that used “pay extra”. Sending every message to a model adds latency even when the rules already have the full answer. Selective GPT-4.1 mini calls fixed both with two requests across 209 examples. I chose GPT for the demo comparison because it supported schema-constrained replies and handled more paraphrases than the smaller local Qwen model. Qwen keeps prompts on-device and needs no paid key. Rules remain the default so API use is explicit.

## Trade-offs and failure modes

The biggest weakness is that agreement on known filters cannot prove we captured every unfamiliar word. Both parsers could overlook a new fabric or a negation. Conversely, rejecting any change to an explicit filter can block a useful model correction. During testing, “I'm” produced a false size M and “won't cost more than” reversed a ceiling. Both now have regression checks. A matching help keyword can still surface a general policy for a more specific question. I would monitor clarifications, reviewed citation relevance, model failures and invalid displayed rows.

The evaluation favours common query shapes. It measures wrong rows separately from omissions because a false price can directly mislead a buyer. Eleven unsupported questions are too few to establish reliable abstention. I skipped conversation memory, multilingual handling, configurable personas, Docker and external hosting to focus on single-message correctness.

## Next two weeks

1. Collect independently written paraphrases and unsupported policy questions. Reserve some for testing before changing the parser.
2. Check catalog shapes and topic links on every data update. Add negative cases for changed headings, missing attributes and misleading descriptions.
3. Compare the current rewrite with explicit per-filter evidence spans on the reserved messages. Track budget violations separately from omissions, and measure the extra latency before adopting it.
