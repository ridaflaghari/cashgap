# cashgap

Finds companies that report a profit while running short of cash.

A profitable company can still struggle to pay its bills: customers pay late, inventory builds up, or debt falls due. cashgap scans every company that files annual figures with the SEC, lists the ones where profit and cash are pulling apart, and shows where the cash went.

![Start page, demo mode](docs/home.png)
![One company, demo mode](docs/company.png)

*Demo mode: the companies in these pictures are invented.*

## What it does

- **Market scan:** companies that made at least $5M of profit while their operations used up cash, or whose investment was more than operations brought in, with the main reason
- **Verdict:** one plain sentence on whether the cash backs up the profit
- **Where the cash went:** from net income to the change in cash, step by step
- **Warning signs:** up to nine checks, such as customers paying later, inventory building up, and debt due within a year
- **The year ahead:** what is left if next year repeats this one, and how many days of faster collection or leaner inventory would close the gap

## Run it

Needs [Python](https://www.python.org/downloads/) 3.10 or newer.

- **Windows:** double-click `start.bat`
- **Mac or Linux:** run `python3 start.py` in this folder

The first run installs what the app needs and asks for your name and email, because the SEC asks every tool to identify itself. They stay in your user folder, outside the project. No key or payment is needed.

**Demo mode, no connection needed:** `python start.py demo`. **Tests:** `python -m pytest`

## Design decisions

- **No AI and no hidden score.** The verdict comes from rules anyone can read in `app/cash.py`, and every sign shows its own figures.
- **The steps always add up.** What the named lines don't explain is shown as "everything else", never dropped.
- **Leaning on lenders is not the same as being short of cash.** Large, healthy companies often have more debt due than cash because they renew it. They get their own verdict.
- **Banks, insurers and other financial companies are left out.** Customers' money moves through their operating cash flow, so the comparison would mislead.
- **Figures must cover the same year.** The scan skips a company if its profit and cash figures end on different dates.
- **Missing isn't zero.** If a company doesn't report receivables, the check is left out instead of passed.

## Known limits

- A flag is a reason to look closer, not a prediction. Growing companies and home builders often spend cash ahead of sales.
- Annual figures only, so the picture can be up to a year old.
- One-off items can move profit and cash apart for good reasons. Read the filing before drawing a conclusion.
- Some companies label figures in unusual ways, so a line can be missing.
- The limits behind "Watch" and "Problem" are rules of thumb, set in `app/cash.py`.

## Layout

| File | Job |
|---|---|
| `app/cash.py` | The bridge, warning signs and verdict |
| `app/scan.py` | The market scan |
| `app/financials.py` | Raw SEC facts to clean fiscal years |
| `app/concepts.py` | Line items and their XBRL tags |
| `app/sec.py` | SEC requests, speed limit, cache |
| `static/` | The page |
