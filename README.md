# Japply

**Know when a university opens its admission call.**

Pick a course, leave your email, and Japply watches the official admission pages for you.
When one changes, you get an email with the opening date and deadline if the page states them, what is new, and a link to the page.
It starts with master's courses (MSc) in Italy. The name is *japa* + *apply*.

![The Japply website, with Physics picked and an email address filled in](docs/images/website.png)

[How it works](#how-it-works) · [Run it](#run-it) · [Settings](#settings) · [Backend](#backend) · [Website](#website) · [Data](#course-and-school-data) · [Tests](#tests) · [Put it on a server](#put-it-on-a-server)

## How it works

<p>
  <img src="docs/images/phone-start.png" width="32%" alt="Step 1: the country, Italy">
  <img src="docs/images/phone-course.png" width="32%" alt="Step 2: searching for a course">
  <img src="docs/images/phone-done.png" width="32%" alt="Step 3: signed up, check your inbox">
</p>

1. **Pick a course.** There are 100 subjects to choose from. Searching for the name of a course works too, so "cosmology" leads to Astrophysics.
2. **Confirm your email.** You then get the matching courses, plus courses in related subjects.
3. **Get alerts.** Japply reads the admission pages every day and emails you when a page covering your subject, or a related one, changes.

Every email has a link that stops the alerts and deletes your details. Addresses never confirmed are deleted after a week.

<details>
<summary>See an alert email</summary>
<br>
<img src="docs/images/alert-email.png" width="380" alt="A sample alert from the made-up University of Amor, showing what was added to its admission page">

This is the built-in sample. University of Amor and its dates are made up.
</details>

### What it covers

As of 25 December 2026:

| | |
| --- | --- |
| Courses | 2,653 two-year master's courses at 93 Italian universities |
| Pages watched | 92 admission pages and 3 PDFs, from 85 universities |
| Not watched | 8 universities. Their courses are listed, but they send no alerts |
| Call dates | Known for only 6 courses. For the rest, the site says to check the university's page |

When a change states an opening date or deadline clearly, in English or Italian, the email says it and quotes the page. When it doesn't, the email says so instead of guessing. Always confirm dates on the official page.

## Run it

You need Python 3.9 or newer and Node 20.9 or newer.

```
git clone https://github.com/amorgrace/japply.git
cd japply
bash scripts/start.sh
```

This installs what is missing, starts the backend and the website, and prints the address to open: http://localhost:3000.
On a Mac it also prints an address that a phone on the same Wi-Fi can open.

You don't need a mail account to try it. Until you add one, emails are saved in `output/emails/`, as text and as a web page you can open.

## Settings

`start.sh` creates a `.env` file from `.env.example`. Fill it in to send real emails. Never commit it.

| Setting | What it is |
| --- | --- |
| `ALERT_EMAIL` | Your own address. It gets every change, and a warning when a page can't be read |
| `SMTP_HOST`, `SMTP_PORT` | The mail server. Set to Gmail by default |
| `SMTP_USER`, `SMTP_PASSWORD` | The account that sends the emails. For Gmail, use an [app password](https://myaccount.google.com/apppasswords), not your normal one |
| `MAIL_FROM`, `REPLY_TO` | With a mail service, the address emails come from and where replies go. Leave empty for Gmail |
| `SIGNUPS_PER_VISITOR`, `SIGNUPS_PER_DAY` | [Sign-up limits](#sign-up-limits), 20 and 100 by default |
| `WEBSITE_URL` | Where links in emails point. `start.sh` sets this for you |
| `CHECK_HOUR`, `TIMEZONE` | When the daily check runs. 8 AM Lagos time by default |

## What is in the project

| Folder | What it holds |
| --- | --- |
| `japply/` | The backend, in FastAPI with a SQLite database. It checks the pages, matches courses and sends the emails |
| `web/` | The website, in Next.js |
| `data/` | The universities, subjects, courses and pages to watch |
| `scripts/` | Start everything, run a check, or rebuild the course list |
| `deploy/` | Put Japply on a server |
| `tests/` | Tests for the backend and the data |

## Backend

To run it without the website:

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn japply.main:app
```

Skip the `cp` line if you already have a `.env`. Then open http://127.0.0.1:8000/docs to use it from the browser:

| Endpoint | What it does |
| --- | --- |
| `GET /pages` | Every page being watched and how its last check went |
| `GET /changes` | The latest changes found |
| `POST /check` | Check every page now |
| `POST /test-email` | Send yourself the sample alert |

The website uses the endpoints under `/api`, which are listed there too.

### How checks run

- The first check only saves each page. Later checks compare against the saved copy and email what changed.
- Checks run every day at `CHECK_HOUR` while the app is running, and at startup if the last one was over a day ago.
- A page that can't be read three checks in a row is reported to `ALERT_EMAIL`.

To run one check without starting the app, use `python scripts/check_now.py`.

### Check which pages can be read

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

## Website

To work on the website with live reload, keep the backend running and use a second terminal:

```
cd web
npm install
npm run dev
```

It looks for the backend at `http://127.0.0.1:8000`. Set `BACKEND_URL` to use another address.

## Course and school data

| File | What it holds |
| --- | --- |
| `data/italy_schools.json` | The universities, with the official admissions page to watch. Edit by hand |
| `data/subjects.json` | The subjects a user can pick, the related ones to suggest (closest first) and the Italian degree classes behind each. Edit by hand |
| `data/italy_courses.json` | Every two-year master's course in Italy, built from [Universitaly](https://www.universitaly.it), the official portal |
| `data/italy_call_pages.json` | The pages Japply watches |

To refresh the courses, run this. It takes about a minute, and keeps any dates in `windows`:

```
python scripts/build_courses.py
```

Medicine, dentistry, veterinary medicine, pharmacy, primary education and the full law degree are missing on purpose:
in Italy they are single five or six year degrees, not master's courses.

## Tests

With the backend set up and `.venv` active:

```
pip install -r requirements-dev.txt
pytest
```

## Put it on a server

You need an Ubuntu server (22.04 or newer) with 2 GB of memory, a domain, and an account with a mail service.
The commands to paste are in [server.txt](server.txt).

1. **Install.** `deploy/install.sh` installs Docker, then checks which school pages the server can read. Some universities refuse server addresses, so do this before you pay for a long plan. It needs no domain.
2. **Point the domain.** At the company that sold it, add an `A` record with the server's IP address. Ports 80 and 443 must be open if your server company has its own firewall.
3. **Set up mail.** Verify the domain with the mail service and get its SMTP details.
4. **Go online.** `deploy/start.sh` asks for the settings, starts everything and sends you a test email.

| Mail service | Server | Port | User name | Free plan, December 2026 |
| --- | --- | --- | --- | --- |
| [Resend](https://resend.com) | `smtp.resend.com` | 2587 | `resend` | 100 emails a day |
| [Brevo](https://www.brevo.com) | `smtp-relay.brevo.com` | 2525 | shown in your account | 300 emails a day |

Those ports are on purpose. Some server companies, such as DigitalOcean, block the usual 587.

Three containers run, described in `compose.yaml`: the backend, the website, and [Caddy](https://caddyserver.com), which gets the HTTPS certificate and renews it.
Only the website and `/api` can be reached from outside. The rest of the backend has no login, so keep ports 8000 and 3000 private.

The database is in the Docker volume `japply_data` and stays when you update. Nothing copies it elsewhere, so turn on backups at your server company.

### Sign-up limits

Each address on the internet can sign up `SIGNUPS_PER_VISITOR` times in 24 hours, and everyone together `SIGNUPS_PER_DAY` times. After that the website asks people to come back tomorrow.
The form also has a hidden field that only bots fill in. The counts start again when the app restarts.
