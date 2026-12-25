# japply

Watches university admission pages and emails people when a call opens or changes. Starting with MSc courses in Italy.

- `japply/` is the FastAPI backend. It checks the pages, matches courses and sends the emails.
- `web/` is the Next.js website where people pick a course and sign up.

## Run everything

```
bash scripts/start.sh
```

This starts the backend and the website and prints the addresses. It needs Python 3.9 or newer and Node 20.9 or newer.
A phone on the same Wi-Fi can open the website too.

## Set up the backend alone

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

## Sign-ups

1. Someone picks a course on the website and enters their email. They get a link to confirm it.
2. After they confirm, they get the matching courses, then an email each time a page covering their course or a related one changes.
3. Every email has a link that stops the alerts and deletes their details. Addresses never confirmed are deleted after a week.

`data/subjects.json` lists the courses people can pick and what is related to each.
`data/italy_courses.json` lists which university teaches what.

The website passes on only `/api`. Everything else in the backend has no login, so don't expose port 8000 to the internet.
Gmail limits how many emails an account can send each day, so use a mail service before there are many subscribers.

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

## Tests

```
pip install -r requirements-dev.txt
pytest
```
