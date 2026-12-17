# Design decisions

## What counts as a match

A result is one purchasable variant. All filters must hold together and stock must be positive. Three SKU strings occur on two products each, with different prices, so identity is (product ID, SKU). I show up to three results ordered by selling price, then product ID and SKU. Two sizes of the same style can appear. A strict “under ₹1,500” excludes ₹1,500. “Up to” includes it. Amounts are whole rupees. Missing limits are different from zero.

A trouser number means waist in inches unless marked as inseam. Colours are literal, so off white and white differ. Cotton includes cotton blends and cotton silk. “Not expensive” affects ordering without inventing a ceiling. For “wedding, not too flashy” I require a wedding tag and explicit plain work or no embellishment. That narrow interpretation is visible in the reply. “This in XL” needs a product reference, so I ask for one. Each message stands alone.

## How a message flows

1. The CLI and local web page call the same answer function. A help topic routes to a current Markdown section. The reply quotes its contents and carries article, version, section and URL. Articles without a heading use the page itself.
2. Otherwise a small parser recognises catalog vocabulary, synonyms, exclusions, dimensions and price bounds. Unrecognised words can trigger clarification or an admission that there is no verified answer.
3. Search checks every variant, sorts eligible rows and displays the first three. No match means no results. I chose to avoid suggesting alternatives that would change the shopper's constraints.

## Why these choices

There are 537 rows. A scan is easy to audit, and semantic similarity cannot enforce a budget or prove that the requested size is in stock. Only variant records supply price and stock. For 53 sparse listings I derive missing facts from the regular title layout at load time. I leave the source files intact and keep seller descriptions out of the decision path. Missing evidence fails a filter, including “not embroidered” when decoration is unknown.

There are just 22 current help sections. An explicit topic map and verbatim extracts keep links and facts together. Filtering on current status removes the obsolete 14-day policy. The web demo links to the bundled sections as well as the supplied URLs because the store is fictional. I chose these small, offline rules over a hosted model or embeddings to keep runs repeatable and avoid uncertain matches on policies. A model could help interpret indirect wording. I would still validate every proposed filter in code.

## Trade-offs and failure modes

The part I like least is how easy it is for a polite introduction to hide an otherwise valid search. Discarding every unfamiliar word risks dropping a real constraint. For now I prefer asking again. A topic keyword can also surface general policy when a more specific question is unanswered. A renamed heading can break a route, and a new legacy title layout would need a parser change. I would review clarification and no-match rates, sample cited answers for relevance and treat any invalid displayed price or stock as urgent.

The evaluation favours common query shapes. It measures wrong rows separately from omissions because a false price can directly mislead a buyer. Eight unknown questions are too few to establish reliable abstention. I skipped conversation memory, multilingual handling, configurable personas, Docker and external hosting to focus on single-message correctness.

## Next two weeks

1. Collect independently written paraphrases and unsupported policy questions. Reserve some for testing before changing the parser.
2. Check catalog shapes and topic links on every data update. Add negative cases for changed headings, missing attributes and misleading descriptions.
3. Compare a constrained model-based parser against the rules on the reserved messages. Adopt it only if it recovers useful requests without increasing invalid rows or unsupported answers. Keep variant filtering and citation selection independently verifiable.
