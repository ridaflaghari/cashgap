# cashgap

[![tests](https://github.com/ridaflaghari/cashgap/actions/workflows/tests.yml/badge.svg)](https://github.com/ridaflaghari/cashgap/actions/workflows/tests.yml)

**Finds companies that report a profit while running short of cash, and shows where the cash went.**

![Market scan](docs/home.png)

*The companies in these pictures are invented. The live app uses real SEC filings.*

## Why I built it

In a finance role, I worked on an entity that looked profitable on paper but was heading for a cash shortfall. The income statement didn't show it. The cash flow did. I wanted to see how often the same pattern turns up in public companies, so I built a tool that checks all of them.

## What it does

**1. Scans the market.** It lists every company that made at least $5M of profit while its operations used up cash, with the main reason: customers owing more, money tied up in inventory, or something else.

**2. Gives a plain verdict on any company,** backed by up to nine warning signs.

![One company](docs/company.png)

**3. Follows the money,** step by step from net income to the change in cash.

![From profit to cash](docs/bridge.png)

**4. Looks a year ahead.** It works out what is left if next year repeats this one and debt due is repaid. Sliders show what would close the gap, such as customers paying 20 days sooner.

## The finance decisions behind it

- **Short of cash and leaning on lenders are different things.** Large, healthy companies often have more debt due than cash, because they renew it. They get their own verdict.
- **Banks and insurers are left out.** Customers' money moves through their operating cash flow, so the comparison would mislead.
- **The steps always add up.** Anything the named lines don't explain is shown as "everything else", never dropped.
- **Missing isn't zero.** If a company doesn't report receivables, that check is left out instead of passed.
- **No AI and no hidden score.** The verdict comes from rules anyone can read in [`app/cash.py`](app/cash.py).

## How it works

```mermaid
flowchart LR
  A[SEC data for every company] --> B[Market scan]
  C[One company's filings] --> D[Clean fiscal years]
  D --> E[Profit to cash steps]
  D --> F[Warning signs]
  E --> G[Verdict and year ahead]
  F --> G
```

Python and FastAPI on the server, plain JavaScript on the page. It needs no key and no paid data.

## Run it

You need [Python](https://www.python.org/downloads/) 3.10 or newer. Download this repository (**Code**, then **Download ZIP**), extract it, then:

- **Windows:** double-click `start.bat`
- **Mac or Linux:** run `python3 start.py`

The first run asks for your name and email, because the SEC asks every tool to identify itself. They stay on your computer. The first scan takes up to a minute.

To try it without a connection, run `python start.py demo`. To run the tests, `python -m pytest`.

## Limits

- **A flag means look closer, not trouble ahead.** Growing companies and home builders often spend cash ahead of sales.
- It uses annual figures, so the picture can be up to a year old.
- One-off items can separate profit and cash for good reasons. Read the filing before drawing a conclusion.
- The limits behind "Watch" and "Problem" are rules of thumb.
- This is analysis for learning, not investment advice.

## About

Built by [Rida Fatima](https://www.linkedin.com/in/ridaflaghari/), a Master of Business Analytics student at UBC Sauder with a background in finance. I wrote the code with Claude, an AI assistant. The idea, the finance logic I wanted to test, and the review are mine.

See also [financetoday](https://github.com/ridaflaghari/financetoday), which reads any company's 10-K against last year and its industry.

Industry labels come from [FinanceDatabase](https://github.com/JerBouma/FinanceDatabase) (MIT licence).
