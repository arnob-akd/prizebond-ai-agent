<!-- Header: the colours are random each time the image is fetched -->
<img src="https://capsule-render.vercel.app/api?type=waving&color=gradient&height=220&section=header&text=Prize%20Bond%20Checker&fontSize=56&fontColor=ffffff&animation=fadeIn&fontAlignY=38&desc=A%20Telegram%20bot%20for%20Bangladesh%20prize%20bond%20draws&descAlignY=60&descSize=18" width="100%" alt="Prize Bond Checker header" />

<div align="center">

<a href="https://readme-typing-svg.demolab.com">
  <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=20&duration=3200&pause=900&color=22D3EE&center=true&vCenter=true&width=720&height=44&lines=Type+or+paste+your+7-digit+bond+numbers;Or+snap+a+photo+of+your+bond;Matched+against+the+latest+draw+result;Your+bond+numbers+are+never+saved" alt="Typing animation: type or paste your numbers, or send a photo" />
</a>

<br/>

<a href="https://t.me/pbond_bot"><img src="https://img.shields.io/badge/Telegram-%40pbond__bot-26A5E4?style=for-the-badge&logo=telegram&logoColor=white" alt="Telegram bot" /></a>
<img src="https://img.shields.io/badge/status-private%20beta-f59e0b?style=for-the-badge" alt="Status: private beta" />
<img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
<img src="https://img.shields.io/badge/MySQL-8-4479A1?style=for-the-badge&logo=mysql&logoColor=white" alt="MySQL" />
<img src="https://img.shields.io/badge/Gemini-photo%20reading-8E75B2?style=for-the-badge&logo=googlegemini&logoColor=white" alt="Gemini" />

<br/><br/>

<img src="assets/banner.svg" width="100%" alt="Animated illustration: a bond number is scanned and the bot replies that it won first prize" />

<br/>

**[Features](#features)** · **[How it works](#how-it-works)** · **[Try it](#try-it)** · **[Commands](#commands)** · **[Privacy](#privacy)** · **[Setup](#setup)** · **[Limits](#limits)** · **[Roadmap](#roadmap)**

</div>

<img src="assets/divider.svg" width="100%" alt="" />

## What is this?

Every prize bond draw publishes a list of winning numbers as a PDF. Checking a stack of bonds against it by eye is slow, and one wrong digit changes the answer.

**Prize Bond Checker** is a Telegram bot that does the matching for you. Type or paste your 7-digit numbers (Bangla or English digits), or send a photo of your bond, and it replies in seconds: **won**, **a near miss that deserves a second look**, or **no prize**. Every reply says which draw it checked against.

> **Unofficial.** This is a personal project, not a Bangladesh Bank service. Always confirm a win with Bangladesh Bank before acting on it.

<img src="assets/divider.svg" width="100%" alt="" />

## Features

| | |
|---|---|
| **Type, paste or snap** | Send numbers as text, or a photo of one or more bonds. |
| **Bangla digits welcome** | `০৯২৩২৮৩` and `0923283` mean the same thing to the bot. |
| **Near-miss warnings** | If a number is within 2 digits of a winning number, the bot flags it. This catches typos and misread photos, the failure that matters most: *missing a real win*. |
| **Always says which draw** | Every reply starts with `Checked against: <draw>`, so an outdated result can never pass silently. |
| **New-result notices** | Opt in with `/subscribe` and the bot tells you when a new result is loaded. |
| **Private by design** | Numbers and photos are not saved. See [Privacy](#privacy). |
| **Admin tools** | The admin loads each new result PDF, which is checked (exactly 46 prize numbers) before it replaces the old one. |
| **Abuse limits** | Per-person and daily limits on photo reading protect the free vision quota. |

<img src="assets/divider.svg" width="100%" alt="" />

## How it works

```mermaid
flowchart LR
    U(["You"]) -->|"type or paste numbers"| B["Telegram bot"]
    U -->|"send a photo"| B
    B -->|"photo"| V["Gemini vision<br/>reads the digits"]
    V -->|"7-digit numbers"| M["Matcher"]
    B -->|"numbers"| M
    R[("Result PDF<br/>46 prize numbers")] --> M
    M -->|"WIN, near miss or no prize"| B
    B -->|"reply + draw label"| U
```

**The result PDF is the source of truth.** The prize numbers are read straight from the official PDF as text, so they are exact. The AI is only used for reading *your* photo, and its output is always checked against the exact list.

<details>
<summary><b>What counts as a win?</b> (click to expand)</summary>

<br/>

One draw has **46 winning numbers**. Each number wins in every bond series, so the 7-digit number is all that matters.

| Prize | Amount (Tk) | Numbers |
|---|---:|---:|
| 1st | 600,000 | 1 |
| 2nd | 325,000 | 1 |
| 3rd | 100,000 | 2 |
| 4th | 50,000 | 2 |
| 5th | 10,000 | 40 |

The result notice states that prize money is taxed at source (25%), so the amounts the bot prints are **before tax**.

**Near misses.** If your number is not a winner but differs from one in at most **2 digits**, the bot says so, with the closest winning number. A one-digit difference is usually a typo or a misread photo, so it is worth checking the bond again.

</details>

<details>
<summary><b>What happens on draw day?</b> (click to expand)</summary>

<br/>

```mermaid
sequenceDiagram
    participant A as Admin
    participant B as Bot
    participant S as Subscribers
    A->>B: result PDF + caption "126th draw, ..."
    B->>B: validate (exactly 46 numbers)
    B-->>A: New result saved
    A->>B: /announce
    B-->>A: preview + subscriber count
    A->>B: /announce yes
    B->>S: "A new result is out"
    S->>B: bond numbers or a photo
    B-->>S: result (with the draw label)
```

The two-step `/announce` is deliberate: a notice cannot be unsent, so the admin sees a preview first.

</details>

<img src="assets/divider.svg" width="100%" alt="" />

## Try it

The bot is in a small private beta, so it may not answer yet. When it is open, message **[@pbond_bot](https://t.me/pbond_bot)** and try:

<details>
<summary><b>Things to send</b> (click to expand)</summary>

<br/>

| You send | You get |
|---|---|
| `0923283 0123456` | A result line for each number |
| `০৯২৩২৮৩` | Same as above, Bangla digits understood |
| A photo of your bond | The numbers it read, and their results |
| `/check 1234567 7654321` | The same as typing the numbers |
| `/result` | Which draw the bot is using right now |
| `/subscribe` | A message when a new result is loaded |
| `/privacy` | Exactly what is and is not stored |

</details>

<img src="assets/divider.svg" width="100%" alt="" />

## Commands

<details open>
<summary><b>For everyone</b></summary>

<br/>

| Command | What it does |
|---|---|
| *(just type numbers)* | Checks them, nothing is saved |
| *(send a photo)* | Reads the numbers from the photo and checks them |
| `/check 1234567 7654321` | Same as typing the numbers |
| `/result` | Shows which draw is loaded |
| `/subscribe` · `/unsubscribe` | Join or leave new-result notices (stores only your Telegram chat ID) |
| `/privacy` | What is stored and what is not |
| `/help` · `/start` | Help and welcome |

</details>

<details>
<summary><b>For the admin</b></summary>

<br/>

| Command | What it does |
|---|---|
| *(send a PDF with a caption)* | Loads a new result, for example the caption `126th draw, 31 Jan 2027` |
| `/add` · `/list` · `/delete` | Manage the admin's saved bonds |
| `/clear` then `/clear yes` | Delete all saved bonds (two steps on purpose) |
| `/check` | Check the saved bonds |
| `/subscribers` | How many people are subscribed (just the count) |
| `/announce` then `/announce yes` | Preview, then send the new-result notice |
| `/myid` | Show your Telegram ID |

Admin commands are tied to Telegram user IDs listed in `.env`, not to a username.

</details>

<img src="assets/divider.svg" width="100%" alt="" />

## Privacy

| Thing | What happens |
|---|---|
| Numbers you type or paste | Used to answer you, **not saved** |
| Photos | Held in memory while being read, **not saved**. To read the digits, the photo is sent to Google's Gemini, which handles it under Google's own terms |
| `/subscribe` | Only your Telegram chat ID is stored, until you send `/unsubscribe` |
| Abuse limits | A short in-memory photo counter per person. It lives in memory only and resets when the bot restarts |
| Telegram | Telegram keeps your chat history. Whoever runs the bot can technically see messages sent to it, but the bot does not log or save them |

The same text is in the bot itself under `/privacy`.

<img src="assets/divider.svg" width="100%" alt="" />

## Setup

<details>
<summary><b>Run your own copy</b> (click to expand)</summary>

<br/>

**You need:** Python 3.10 or newer (built and run on 3.14), MySQL 8, a Telegram bot token from [@BotFather](https://t.me/BotFather), and a Gemini API key (a free tier exists) if you want photo reading.

**1. Get the code**

```bash
git clone https://github.com/arnob-akd/prize-bond-bot.git
cd prize-bond-bot
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux
pip install -r requirements.txt
mkdir data
```

**2. Create the database and a limited MySQL user**

```sql
CREATE DATABASE prize_bond_db;
CREATE USER 'bondbot'@'localhost' IDENTIFIED BY 'choose-a-strong-password';
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE ON prize_bond_db.* TO 'bondbot'@'localhost';
FLUSH PRIVILEGES;
```

The bot only gets rights inside its own database. It does not run as `root`.

**3. Configure**

Copy `.env.example` to `.env` and fill it in. Never commit `.env`.

| Variable | Meaning |
|---|---|
| `TELEGRAM_BOT_TOKEN` | Token from BotFather |
| `ALLOWED_USER_IDS` | Admin Telegram IDs, comma separated (send `/myid` to the bot to find yours) |
| `PUBLIC_MODE` | `false`: only admins can use the bot. `true`: everyone can use the public commands |
| `GEMINI_API_KEY` | For photo reading |
| `PHOTO_LIMIT_PER_USER` · `PHOTO_LIMIT_GLOBAL_PER_DAY` | Photo limits (per person per hour, and for everyone per day) |
| `DB_HOST` · `DB_USER` · `DB_PASSWORD` · `DB_NAME` | MySQL connection |

**4. Run**

```bash
python telegram_bot.py
```

On Windows, `run_bot.bat` restarts the bot if it ever stops.

**5. Load a result**

In Telegram, send the draw's result PDF to the bot **as a file with a caption**, such as `125th draw, 1 Nov 2026`. The bot checks it has exactly 46 prize numbers before it replaces the old result.

</details>

<details>
<summary><b>Project layout</b></summary>

<br/>

```text
prize-bond-bot/
├── telegram_bot.py    # the bot: commands, limits, notices
├── main.py            # the same core as a small terminal menu (admin)
├── database.py        # MySQL: bonds and subscribers (parameterized queries)
├── reader.py          # reads the 46 prize numbers from the result PDF
├── matcher.py         # exact match and near-miss (up to 2 digits)
├── vision.py          # Gemini photo reading, with retry on server errors
├── run_bot.bat        # Windows: restart the bot if it stops
├── requirements.txt
├── .env.example
└── assets/            # the animated SVGs used in this README
```

</details>

<img src="assets/divider.svg" width="100%" alt="" />

## Limits

<details open>
<summary><b>Being honest about what it cannot do</b></summary>

<br/>

- **Photo reading can misread digits.** In two tests on an image of a result table, the vision model misread 5 of 46 numbers in one run and 10 of 40 in another (a 4 read as an 8 was the classic). That is why the near-miss check exists, and why the bot tells you to compare the numbers with your bond. Accuracy on photos of real bonds has not been measured yet.
- **A near-miss check only goes so far.** Numbers that are wrong in 3 or more digits are not flagged.
- **It runs on a laptop.** It may be offline at times, and there is no automatic detection of a new result yet. The admin loads each result.
- **One result at a time.** The bot only knows the draw that is loaded, which is why every reply names it.
- **Replies are in English** for now.
- **Free quotas are shared.** Photo reading depends on a free-tier vision quota, so limits apply.

</details>

<img src="assets/divider.svg" width="100%" alt="" />

## Roadmap

- [x] Terminal version with a MySQL database
- [x] Exact result numbers read from the PDF
- [x] Telegram bot with an admin / public split
- [x] Photo reading with Gemini, with retry and limits
- [x] Near-miss warnings, Bangla digits, draw label in every reply
- [x] Opt-in new-result notices
- [ ] Small private beta, then a wider launch
- [ ] Replies in Bangla
- [ ] Detect new results automatically, with the admin approving before anything is sent
- [ ] Always-on hosting
- [ ] Block abusive users
- [ ] Cache the parsed result, and add tests

<img src="assets/divider.svg" width="100%" alt="" />

## About the author

<div align="center">

**Arnob Das**, CSE student at AIUB. This project was built step by step while moving to Python from a C++ and Java background.

<a href="https://github.com/arnob-akd"><img src="https://img.shields.io/badge/GitHub-arnob--akd-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub" /></a>
<a href="https://codeforces.com/profile/Arnobakd"><img src="https://img.shields.io/badge/Codeforces-Arnobakd-1F8ACB?style=flat-square&logo=codeforces&logoColor=white" alt="Codeforces" /></a>
<a href="https://www.linkedin.com/in/arnobakd"><img src="https://img.shields.io/badge/LinkedIn-arnobakd-0A66C2?style=flat-square&logo=linkedin&logoColor=white" alt="LinkedIn" /></a>

</div>

> **Disclaimer.** This bot is unofficial and can make mistakes. It is not affiliated with Bangladesh Bank. Prize amounts shown are before tax. Always confirm a win with Bangladesh Bank.

<img src="https://capsule-render.vercel.app/api?type=waving&color=gradient&height=120&section=footer" width="100%" alt="" />