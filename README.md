# NuShop shopping assistant

The same Python function answers a single shopping or policy question in the CLI and browser. The rules baseline works offline. In hybrid mode an LLM interprets unresolved wording, including compact amounts like `700rs`. Python chooses variants, prices, stock and policy text in every mode.

## Run from the project root

Use Python 3.12 (tested on 3.12.14). Replace `python` with `py -3.12` or `python3.12` if needed. Install the validator in your active environment.

```sh
python -m pip install -r requirements.txt
```

**One shopper message and the evaluation** require no credentials.

```sh
python -m src.main "cheapest formal trousers in 32"
python -m eval.run
```

**OpenAI hybrid** uses GPT-4.1 mini. Set `OPENAI_API_KEY` in your environment or copy `.env.example` to `.env` and fill in your own key. Keep it private. Running these commands sends unresolved messages and a fixed prompt/schema to OpenAI and may incur API charges. Catalog records and articles stay local.

```sh
python -m src.main --mode openai "dress under 700rs"
python -m src.main --mode openai "I want to buy a tshirt L size under 1000 rs"
python -m src.main --mode openai "Is it possible to order a black dress in medium for less than 3000?"
python -m eval.run --modes rules openai
```

**Optional local comparison** uses [llama.cpp b13435](https://github.com/ggml-org/llama.cpp/releases/tag/b13435) and [Qwen2.5 1.5B Instruct Q4_K_M](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/tree/91cad51170dc346986eccefdc2dd33a9da36ead9). Download the GGUF separately and run this from its folder with llama-server on your PATH.

```sh
llama-server -m qwen2.5-1.5b-instruct-q4_k_m.gguf --host 127.0.0.1 --port 8081 -c 2048 -np 1 -t 6
```

With the server running, use `python -m eval.run --modes rules local` from the project root. Include `openai` as a third mode only if configured. The local client sends no key. A missing key, timeout, provider error or invalid output leaves the baseline response intact. Check route counts for fallback before interpreting scores.

## Checks and local demo

```sh
python -m unittest discover -s eval
python -m src.web
```

Open [NuShop](http://127.0.0.1:8765/). The form starts in local mode. Start Qwen first or choose an alternative below the search box. When no provider is available, rules can still search listed products but may ask for clarification about unfamiliar terms. The example links use rules only. Policy citations open local copies alongside the original URLs, which may not resolve for this fictional store. Ctrl+C stops the server.

With no message argument the CLI reads standard input. Try `Get-Content data/dev_queries.txt | python -m src.main` in PowerShell or `python -m src.main < data/dev_queries.txt` in a POSIX shell. Each line is independent, including lines marked `chain:`.

## Understanding availability

For `dress under 700rs`, the hybrid sends the original words to the model and converts its amount and strict comparison to a ₹699 ceiling. Python independently checks the price before filtering. If the model changes the amount or comparison, the response identifies the rules fallback. Rules-only mode stays offline. For a boundary check, compare `dress under 1200rs` with `dress up to 1200rs`. Only the latter includes the ₹1,200 dress.

The model reads the raw shopper message independently of the catalog. It extracts a category, attributes, exclusions, sizes and price bounds, or identifies a policy question, ambiguity or unsupported request. The inventory check happens in Python. There is no list of unsupported products in the prompt.

A T-shirt in L under ₹1,000 receives an unavailable response. The catalog contains shirts, a different product. The assistant can offer to switch categories and quote the cheapest eligible alternative, ₹700 here. It shows no product cards until the shopper makes a new request. Unknown attributes produce a more cautious message about missing catalog evidence. A known category with no qualifying variant gets an empty reply. A missing item reference prompts a question.

## Measured comparison

One run per mode on 238 identical messages, with both model servers available. Each hybrid attempted 29 requests, including 2 in the original set. The remaining 209 messages stayed on the rules path. Timing covers entire sets and reference scans, with the two hybrid evaluations running concurrently. Outputs and timings can vary.

| Original 209 messages | Rules | GPT hybrid | Qwen hybrid |
|---|---:|---:|---:|
| Invalid rows shown, lower is better | 0/244 | 0/245 | 0/245 |
| Expected top-three rows recovered | 244/245 | 245/245 | 245/245 |
| Exact search replies | 180/181 | 181/181 | 181/181 |
| Correct empty replies, included above | 83/83 | 83/83 | 83/83 |
| Correct section and key fact | 19/20 | 20/20 | 19/20 |
| Unsupported questions declined | 8/8 | 8/8 | 8/8 |
| Elapsed | 0.17 s | 3.84 s | 6.44 s |

| Conversational stress set, 17 messages | Rules | GPT hybrid | Qwen hybrid |
|---|---:|---:|---:|
| Invalid rows shown | No rows | 0/25 | 0/25 |
| Expected top-three rows recovered | 0/25 | 25/25 | 25/25 |
| Exact search replies | 0/10 | 10/10 | 10/10 |
| Correct empty replies, included above | 0/1 | 1/1 | 1/1 |
| Correct section and key fact | 0/5 | 4/5 | 1/5 |
| Unsupported questions declined | 2/2 | 2/2 | 2/2 |
| Elapsed | 0.01 s | 31.18 s | 37.55 s |

| Availability, 12 messages | Rules | GPT hybrid | Qwen hybrid |
|---|---:|---:|---:|
| Unlisted product or attribute identified | 0/9 | 9/9 | 9/9 |
| Vague or incomplete requests clarified | 2/3 | 3/3 | 3/3 |
| Unexpected product rows | 0 | 0 | 0 |
| Elapsed | <0.01 s | 17.67 s | 22.62 s |

An unavailable case passes only with the correct reply type, the requested term in the message and no returned rows. “Do you sell shoes?” moved from unsupported questions into this set because the catalog can answer it. The previous 227 examples plus 11 new cases give 238 total.

The reference scan independently enumerates eligible variants using raw records and legacy descriptions. The app uses legacy titles. Invalid rows fail eligibility or disagree on price, product ID, SKU or stock. Recovery counts expected top-three records regardless of order. Exact search requires the correct reply type and ordered list. Help checks the source URL, including an anchor where available, and a hand-labelled fact.

The original set includes 159 templated searches. The additional cases deliberately stress phrasing that rules struggle with. All sets informed development, including a fix for “I'm” being read as size M. Neither estimates performance on new traffic.

The rules missed an indirect dress search and shipping-fee question. GPT recovered both. Qwen recovered the dress but missed shipping. All three missed “Can I settle up when the parcel arrives?” as a COD question. Qwen's indirect policy results dropped from 3/5 with the earlier short rewrite to 1/5 with structured extraction. It also missed postage, contact and coupon phrasing. I'd check policy classification separately before relying on the local model for indirect help requests.

See [DECISIONS.md](DECISIONS.md) for the design and trade-offs. Keep the assignment data and solution private.
