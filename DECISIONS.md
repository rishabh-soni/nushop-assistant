# Design decisions

## What counts as a match

A result is one purchasable variant. All filters must hold together and stock must be positive. Three SKU strings occur on two products each, with different prices, so identity is (product ID, SKU). I show up to three results ordered by selling price, then product ID and SKU. Two sizes of the same style can appear. A strict “under ₹1,500” excludes ₹1,500. “Up to” includes it. Amounts are whole rupees. Missing limits are different from zero.

A trouser number means waist in inches unless marked as inseam. Colours are literal, so off white and white differ. Cotton includes cotton blends and cotton silk. “Not expensive” affects ordering without inventing a ceiling. For “wedding, not too flashy” I require a wedding tag and explicit plain work or no embellishment. That narrow interpretation is visible in the reply. “This in XL” needs a product reference, so I ask for one. Each message stands alone.

## How a message flows

1. The CLI and local web page call the same answer function. A help topic routes to a current Markdown section. The reply quotes its contents and carries article, version, section and URL. Articles without a heading use the page itself.
2. A small parser checks known terms and numeric constraints. If wording remains unresolved, a hybrid can ask an LLM to extract intent directly from the original message. The model sees neither the parser output nor a list of what we sell. Pydantic validates the schema, then Python checks product names, attributes and measurements against the text. For compact currency amounts the model supplies the price and comparison first. Python checks them independently because changing “under” to “up to” can admit an ineligible product. A disagreement falls back to the verified rules result.
3. An absent category or unverified attribute gets an explanation. For a compound product name ending in a stocked category, I can offer a clearly labelled switch if the remaining filters match. I never put the alternative in the result list. A supported search with no eligible variant gets an empty result. A genuinely unclear request gets a question.

## Why these choices

There are 537 rows. A scan is easy to audit, and semantic similarity cannot enforce a budget or prove that the requested size is in stock. Only variant records supply price and stock. For 53 sparse listings I derive missing facts from the regular title layout at load time. I leave the source files intact and keep seller descriptions out of the decision path. Missing evidence fails a filter, including “not embroidered” when decoration is unknown.

There are just 22 current help sections. An explicit topic map and verbatim extracts keep links and facts together. Filtering on current status removes the obsolete 14-day policy. The web demo links to the bundled sections as well as the supplied URLs because the store is fictional. I kept retrieval local because a small topic map is easy to inspect and answers need exact citations.

An earlier version asked a model for a shorter phrase, then parsed it with the same limited vocabulary. It lost valid requests for products outside the store. The new schema keeps category and attribute names open. Only the catalog can establish availability. GPT-4.1 mini handles flexible phrasing with schema-constrained output. Local Qwen offers a private alternative. The CLI starts in rules mode, the web form selects local, and sending a question to OpenAI always requires an explicit choice.

## Trade-offs and failure modes

The main risk is an unfamiliar detail that both extractors overlook. A valid JSON object can still miss a fabric, confuse a garment with an occasion or misclassify a service request. I retain explicit filters and prefer clarification on conflicts. The first structured extraction pass exposed extra attributes from the local model. The validator now handles repeated sizes and measurements and checks proposed values against the input. I would monitor false matches, missed modifiers, policy relevance and provider fallbacks.

The evaluation favours common query shapes. It measures wrong rows separately from omissions because a false price can directly mislead a buyer. Ten unsupported questions are too few to establish reliable abstention. I skipped conversation memory, multilingual handling, configurable personas, Docker and external hosting to focus on single-message correctness.

## Next two weeks

1. Collect independently written paraphrases and unsupported policy questions. Reserve some for testing before changing the parser.
2. Check catalog shapes and topic links on every data update. Add negative cases for changed headings, missing attributes and misleading descriptions.
3. Compare the current extraction with explicit per-filter evidence spans on the reserved messages. Track budget violations separately from omissions, and measure the extra latency before adopting it.
