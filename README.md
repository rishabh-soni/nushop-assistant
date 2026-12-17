# NuShop shopping assistant

Search the supplied clothing catalog or ask one store-policy question. The CLI and local web demo use the same offline Python code.

## Run

Install Python 3.12 (tested with 3.12.14). Open a terminal in the directory containing this README. There are no third-party packages to install, no API keys and no index to build. Use `py -3.12` or `python3.12` in place of `python` if required by your system.

Check the installation.

```sh
python --version
```

Run a single shopper message.

```sh
python -m src.main "cheapest formal trousers in 32"
```

Run the evaluation.

```sh
python -m eval.run
```

Other examples and checks

```sh
python -m src.main "navy shirt in L under 1500"
python -m src.main "how long do I have to return something"
python -m src.main "where is my order"
python -m unittest eval.test_assistant
python -m src.web
```

Open [the local demo](http://127.0.0.1:8765/) after the last command. Stop it with Ctrl+C. The demo serves local copies of the current sections alongside the original article URLs. NuShop is fictional, so external URLs may not resolve. The server listens on loopback only.

With no argument the CLI accepts one line at a time from standard input. Try `Get-Content data/dev_queries.txt | python -m src.main` in PowerShell or `python -m src.main < data/dev_queries.txt` in a POSIX shell. Each line is independent, including lines labelled `chain:`.

## Evaluation on the supplied snapshot

| Measure | Result | Interpretation |
|---|---:|---|
| Invalid rows shown | 0/244 | A wrong record, price, stock count or filter match counts here. Lower is better. |
| Expected top-three rows recovered | 244/245 | Across all cases, how many expected result slots were recovered, ignoring order |
| Exact search replies | 180/181 | Right result type and same first three records in price order, including shorter lists |
| Correct empty replies | 83/83 | Explicit no-match response when nothing qualifies |
| Correct section and key fact | 19/20 | Expected article URL with anchor where available, plus a short fact check |
| Unsupported questions declined | 8/8 | Unknown response on questions outside the available evidence |

The search reference enumerates raw variants independently, using descriptions for legacy options. The app uses titles for those options. The comparisons use price, product ID, SKU and stock. Help cases are hand-labelled. These are development checks, heavily weighted towards generated combinations of familiar phrases. They do not estimate general conversational accuracy.

Two misses show the cost of conservative parsing. “Is it possible to order a black dress in medium for less than 3000?” triggers clarification on the introductory words. “Do prices include shipping or do I pay extra?” lacks a recognised delivery-fee phrase. Both deserve better coverage. The evaluation prints every mismatch for review.

See [DECISIONS.md](DECISIONS.md) for assumptions, boundaries and next steps. Keep the assignment data and solution private.
