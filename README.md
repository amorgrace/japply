# japply

Watches university admission pages and emails you when a call opens. Starting with Italy.

## Setup

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Check which pages can be fetched

```
python scripts/check_pages.py
```

This fetches every page and PDF in `data/italy_call_pages.json` and prints one line for each.
The full results, including the text of each page, are saved in `output/`.

| Result | Meaning |
| --- | --- |
| `OK` | The page opened and has readable text |
| `NO DATES` | It opened, but the intake year we expect is not in the text. The page may need a real browser, or it may have changed |
| `EMPTY` | It opened with almost no text, so it probably needs a real browser |
| `BLOCKED` | The site refused the request or showed a bot check |
| `ERROR` | Timeout, certificate problem, missing page or similar |
