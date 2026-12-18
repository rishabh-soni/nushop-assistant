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

With the default GPT-4.1 model, `python -m eval.run --modes rules openai` makes up to 238 API requests. Model outputs can vary. Check the route labels before interpreting a score. A missing key, provider failure or invalid proposal produces a labelled rules fallback. A corrected price comparison is labelled separately.

To repeat the **GPT-4.1 mini** comparison below, use a separate checkout, change the request's `"model"` value in [src/model.py](src/model.py) from `"gpt-4.1"` to `"gpt-4.1-mini"`, then run `python -m eval.run --modes rules openai` with your own key. The evaluator reports the original, conversational and availability groups separately.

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

**GPT-4.1 mini with Python validation passed 237/238 development cases (99.58%).** Offline rules passed 211/238 (88.66%). The CLI and Streamlit default to **GPT-4.1**. The full model has no 238-case score.

### Same 238 questions, three runs

Both live runs used GPT-4.1 mini (`gpt-4.1-mini-2025-04-14`). The evaluation changed only the model ID in each version of the app. The earlier run used `93a4bdc` and the latest used the pipeline in `090f8c0`. Each question counts once in the total.

| Case type | Rules only | GPT-4.1 mini · earlier | GPT-4.1 mini · latest |
|---|---:|---:|---:|
| Exact search replies, including empty results | 180/191 | 190/191 | 191/191 |
| Correct help section and key fact | 19/25 | 18/25 | 25/25 |
| Unsupported questions declined | 10/10 | 10/10 | 9/10 |
| Unlisted products or attributes identified | 0/9 | 9/9 | 9/9 |
| Vague requests clarified | 2/3 | 2/3 | 3/3 |
| **Total** | **211/238** | **229/238** | **237/238** |

The latest run recovered all nine earlier misses, including seven policy questions. One previously correct answer regressed. For “Can I rent a suit?” the assistant asked which item the shopper meant. The shopper had named the item, and the supplied data says nothing about rentals. The expected reply was to acknowledge that gap.

A policy answer must include the expected section URL and key fact. An unavailable reply must identify the missing product or attribute and show no products. A vague request must trigger clarification without product rows.

### Search checks

| Within the 191 searches | Rules only | GPT-4.1 mini · earlier | GPT-4.1 mini · latest |
|---|---:|---:|---:|
| Correct empty replies | 83/84 | 84/84 | 84/84 |
| Expected variant appearances recovered | 520/627 | 618/627 | 627/627 |
| Invalid variant appearances returned | 0/520 | 0/618 | 0/627 |

The reference independently checks raw records, using descriptions for sparse options where the app uses titles. Exact search requires the correct reply type and the full ordered list of price, product ID, SKU and stock, including rows behind **Show More**. A variant counts each time it appears across queries. Rules returned zero invalid rows but missed 107 expected appearances. That is why the evaluation measures both errors and omissions.

### Latest GPT-4.1 mini run

- **Routing.** All 238 requests used the model, with 97 direct interpretations, 141 price comparison corrections and zero rules fallbacks. Replaying the original operators would have admitted four extra ₹1,000 variants across four strict “under ₹1,000” searches.
- **Latency.** Median 1.57 seconds and 95th percentile 2.02 seconds per request, including network time, with two concurrent workers.
- **Usage.** 203,576 input tokens, zero cached input tokens and 14,520 output tokens. At the rates used for this run (USD 0.40 per million input tokens and USD 1.60 per million output tokens), the estimated cost was **$0.1047 total**, about $0.00044 per message.
- **Regression tests.** All 38 offline tests passed separately. They are excluded from the 238-message score.

These are development results from one pass per version. The set includes 159 template-generated searches. On the other 79 messages, rules passed 52 and the latest mini run passed 78. Results can vary across runs and on unseen questions.

See [DECISIONS.md](DECISIONS.md) for the design and trade-offs. Keep the data and solution private.
