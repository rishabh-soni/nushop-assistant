# NuShop shopping assistant

GPT-4.1 interprets every valid submission first. Python verifies filters, searches the catalog and quotes current help sections. Rules are also available offline and take over when the model is unavailable or its proposal fails validation.

## Run

Use Python 3.12 from the project root, preferably in a virtual environment. Tested with Python 3.12.14.

```sh
python -m pip install -r requirements.txt
```

For GPT, set `OPENAI_API_KEY` in the environment or copy `.env.example` to `.env` and fill in your own key. Never commit it. With a key configured, every submitted message in the default mode goes to OpenAI and can incur charges. The app sends the message, instructions and schema. Inventory records and article bodies stay on the machine running the app.

Run a single shopper message.

```sh
python -m src.main "cheapest formal trousers in 32"
```

Run the full **offline baseline** evaluation. No key is needed.

```sh
python -m eval.run
```

Compare both modes on a six-message sample. With a key this makes six API requests.

```sh
python -m eval.run --sample --modes rules openai
```

For the full paired evaluation, `python -m eval.run --modes rules openai` makes up to 238 API requests. Model outputs can vary. Check the route labels before interpreting a score. A missing key, provider failure or invalid proposal produces a labelled rules fallback. A corrected price comparison is labelled separately.

## More ways to try it

```sh
python -m src.main --mode rules "navy shirt in L under 1500"
python -m src.main "tshirt in L under 1000"
python -m src.main "how long can I return something?"
python -m unittest discover -s eval
```

With no message argument, the CLI accepts one question per line from standard input. Try `Get-Content data/dev_queries.txt | python -m src.main --mode rules` in PowerShell or `python -m src.main --mode rules < data/dev_queries.txt` in a POSIX shell. Each line is independent.

## Streamlit demo

Run `python -m src.web` from the project root. This starts Streamlit on the original local port. This loopback-only launcher allows local use without a reviewer password. Running `streamlit_app.py` directly requires the reviewer setting below.

Open [the local demo](http://127.0.0.1:8765/). The search button and example buttons use the selected mode. The five cheapest variants appear first. **Show More** reveals every remaining match without another model call. **Show Less** restores the preview. In the CLI, use `python -m src.main --all "kurta in xxl"` for the full list. Select **Rules only** to skip OpenAI. Select the article title to open the cited section first, followed by the rest of the current article. The CLI prints a local file link to the same content in `.nushop-help/`. The supplied URL is retained for reference because the store is fictional. Ctrl+C stops the server.

### Password-protected Community Cloud demo

Deploy the private GitHub repository from `main` with `streamlit_app.py` and Python 3.12. In Streamlit Secrets, set `OPENAI_API_KEY` and `NUSHOP_REVIEW_SHA256` as top-level TOML strings. Keep both out of Git. Without a model key, the assistant falls back to rules. Without a valid password verifier, the hosted app stays locked.

For setup or rotation, generate a random password and its SHA-256 verifier on a trusted machine. The first line is the password to share privately. The second is the verifier to put in Secrets. Use a long random password, since a fast hash is unsuitable for short or memorable passwords.

```sh
python -c "import hashlib,secrets; p=secrets.token_urlsafe(18); print(p); print(hashlib.sha256(p.encode()).hexdigest())"
```

Verify the sign-in screen while viewer access is restricted. To allow reviewers to open it without an account, make only the Streamlit app public. Its URL and sign-in page may appear in search results. The password check runs before loading the assistant or handling a search. Anyone with the password can use the configured API budget. Restrict sharing again after review. Both modes send submitted questions to the hosted server.

## Results

The full offline run covered 238 messages. The smaller comparison used six live GPT-4.1 mini interpretations recorded before the switch to GPT-4.1. Those six responses were replayed after a boundary error was found. There is no full 238-message score for the deployed GPT-4.1 model.

| Earlier six-message check | Rules | GPT with price validation |
|---|---|---|
| Black dress, medium, under ₹3,000 | Correct | Corrected comparison, correct item |
| T-shirt in L under ₹1,000 | Asked to rephrase | Corrected comparison, unavailable |
| Navy shirt in L below ₹1,500 | Correct empty result | Correct empty result |
| When to send a purchase back | Gave refund timing | Cited return window |
| Personal tracking update | Gave generic tracking timing | Declined |
| Availability of an unspecified item | Asked for item | Asked for item |
| **Expected outcomes** | **3/6** | **6/6 on replay** |

GPT interpreted two strict ceilings as inclusive. The validator now preserves the other filters when the original amount agrees and enforces the explicit comparison. An altered or missing amount triggers fallback. These six development cases expose particular behaviours and cannot estimate general accuracy.

| Offline rules evaluation | Result |
|---|---:|
| Invalid rows shown on original searches | 0/520 |
| Expected rows recovered | 520/521 |
| Exact search replies, including empty replies | 180/181 |
| Correct empty replies | 83/83 |
| Original policy section and key fact | 19/20 |
| Additional conversational search and policy replies | 0/10 and 0/5 |
| Unsupported questions declined across both sets | 10/10 |
| Unlisted categories or attributes recognised | 0/9 |
| Vague requests clarified | 2/3 |

The reference independently enumerates raw variants, using descriptions for sparse options. The app uses legacy titles. Invalid rows disagree on eligibility, price, product ID, SKU or stock. Recovery ignores ordering. Exact replies require the expected type and complete ordered list, including expandable rows. Policy checks compare the section URL and a key phrase. Availability checks require the missing term and zero product rows.

The original set includes 159 templated searches, while the additional cases deliberately test difficult wording. The offline baseline often asks for clarification even when the shopper was specific. In GPT mode, unexplained terms also trigger clarification before the app shows any variants. This protects unfamiliar requirements but can reject harmless wording. Zero invalid rows alone would hide this failure.

See [DECISIONS.md](DECISIONS.md) for the design and trade-offs. Keep the data and solution private.
