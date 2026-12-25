# japply

Watches university admission pages and emails you when something changes. Starting with Italy.

## Setup

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Fill in `.env` to get real emails. Until then, emails are saved in `output/emails/`.

## Run

```
uvicorn japply.main:app
```

Open http://127.0.0.1:8000/docs to use it from the browser:

| Endpoint | What it does |
| --- | --- |
| `GET /pages` | Every page being watched and how its last check went |
| `GET /changes` | The latest changes found |
| `POST /check` | Check every page now |
| `POST /test-email` | Send yourself a sample email |

The first check only saves each page. Later checks compare against the saved copy and email what changed, with the official link.
Checks run every day at `CHECK_HOUR` while the app is running, and at startup if the last one was over a day ago.
A page that can't be read three checks in a row is reported by email too.

To run one check without starting the app, use `python scripts/check_now.py`.

The API has no login, so keep it on your own computer for now.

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

## Course and school data

| File | What it holds |
| --- | --- |
| `data/italy_schools.json` | The universities, with the official admissions page to watch. Edit by hand |
| `data/subjects.json` | The subjects a user can pick, the related ones to suggest (closest first) and the Italian degree classes behind each. Edit by hand |
| `data/italy_courses.json` | Every two-year master's course in Italy, built from Universitaly, the official portal |
| `data/italy_call_pages.json` | The pages Japply watches |

To refresh the courses, run this. It takes about a minute, and keeps any dates in `windows`:

```
python scripts/build_courses.py
```

Medicine, dentistry, veterinary medicine, pharmacy, primary education and the full law degree are missing on purpose:
in Italy they are single five or six year degrees, not master's courses.

## Tests

```
pip install -r requirements-dev.txt
pytest
```
