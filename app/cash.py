"""The cash check: does the profit turn into cash, and is there enough for the year ahead?"""
from __future__ import annotations

from .financials import Year

SYMBOL = {"USD": "$", "EUR": "\u20ac", "GBP": "\u00a3", "JPY": "\u00a5"}


def money(v, currency="USD"):
    a, s = abs(v), "-" if v < 0 else ""
    size, unit = (1e12, "T") if a >= 1e12 else (1e9, "B") if a >= 1e9 else (1e6, "M")
    return f"{s}{SYMBOL.get(currency, currency + ' ')}{a / size:,.{2 if unit != 'M' or a < 1e7 else 1 if a < 1e8 else 0}f}{unit}"


def fcf(y: Year):
    return y.get("cfo") - y.get("capex") if None not in (y.get("cfo"), y.get("capex")) else None


def liquid(y: Year):
    return y.get("cash") + (y.get("investments") or 0) if y.get("cash") is not None else None


def days(y: Year, balance: str, flow: str):
    b, f = y.get(balance), y.get(flow)
    return b / f * y.days if b is not None and f and f > 0 else None


def cycle(y: Year) -> dict:
    r, i, p = days(y, "receivables", "revenue"), days(y, "inventory", "cogs"), days(y, "payables", "cogs")
    known = [x for x in (r, i) if x is not None]
    return {"receivables": r, "inventory": i, "payables": p, "total": sum(known) - p if known and p is not None else None}


def bridge(y: Year, prev: Year | None) -> list[dict] | None:
    """From profit to the change in cash. The two 'other' lines are what is left,
    so the steps always add up to the reported totals."""
    ni, cfo = y.get("net_income"), y.get("cfo")
    if ni is None or cfo is None:
        return None
    steps = [("Net income", ni, "total")]
    parts = [("Depreciation, not paid in cash", y.get("depreciation"), 1), ("Pay in shares, not in cash", y.get("stock_pay"), 1),
             ("Customers owe more", y.get("receivables_up"), -1), ("More money in inventory", y.get("inventory_up"), -1),
             ("Owed to suppliers", y.get("payables_up"), 1)]
    named = 0
    for label, v, sign in parts:
        if v:
            v *= sign
            if v > 0 and label == "Customers owe more":
                label = "Customers owe less"
            if v > 0 and label == "More money in inventory":
                label = "Less money in inventory"
            if v < 0 and label == "Owed to suppliers":
                label = "Paid suppliers down"
            steps.append((label, v, "step"))
            named += v
    if abs(cfo - ni - named) > 0.001 * abs(cfo or 1):
        steps.append(("Everything else in operations", cfo - ni - named, "step"))
    steps.append(("Cash from operations", cfo, "total"))
    free = fcf(y)
    if free is not None:
        steps += [("Invested in the business", -y.get("capex"), "step"), ("Free cash flow", free, "total")]
        out = 0
        for label, k in (("Dividends", "dividends"), ("Share buybacks", "buybacks")):
            if y.get(k):
                steps.append((label, -y.get(k), "step"))
                out += y.get(k)
        change = y.get("cash_change")
        # two balances can be compared only when both use the same definition of cash
        if change is None and prev and "cash" in y.items and "cash" in prev.items and y.items["cash"].tag == prev.items["cash"].tag:
            change = y.get("cash") - prev.get("cash")
        if change is not None:
            steps += [("Borrowing, deals and everything else", change - free + out, "step"), ("Change in cash", change, "total")]
    return [{"label": a, "value": b, "kind": c} for a, b, c in steps]


def signs(years: list[Year]) -> list[dict]:
    """The warning signs a treasurer would look for, each with its own evidence."""
    y, prev = years[-1], years[-2] if len(years) > 1 else None
    m = lambda v: money(v, y.currency)
    out = []

    def add(name, level, text):
        out.append({"name": name, "level": level, "text": text})

    ni, cfo, free = y.get("net_income"), y.get("cfo"), fcf(y)
    recent = [x for x in years[-3:] if None not in (x.get("net_income"), x.get("cfo"))]
    if ni is not None and cfo is not None:
        if ni <= 0:
            add("Profit into cash", "watch" if cfo > 0 else "problem", f"There was no profit: a loss of {m(-ni)}. Operations {'brought in' if cfo > 0 else 'used'} {m(abs(cfo))}.")
        else:
            rate, total = cfo / ni, sum(x.get("net_income") for x in recent)
            long = sum(x.get("cfo") for x in recent) / total if total > 0 else None
            level = "problem" if cfo < 0 or (long is not None and long < 0.5) else "watch" if rate < 0.8 or (long is not None and long < 0.8) else "ok"
            text = f"Operations used {m(-cfo)} of cash in a year with {m(ni)} of profit." if cfo < 0 else f"Each 1.00 of profit brought in {rate:.2f} of cash."
            if long is not None and len(recent) == 3:
                three = sum(x.get("cfo") for x in recent)
                text += (f" Over three years, {m(total)} of profit came with {m(abs(three))} of cash {'used' if three < 0 else 'brought in'}."
                         if cfo < 0 else f" Over three years it was {long:.2f}.")
            add("Profit into cash", level, text)
    if free is not None:
        before = fcf(prev) if prev else None
        level = "ok" if free >= 0 else "problem" if before is not None and before < 0 else "watch"
        add("Cash after investment", level, f"{m(free)} was left after {m(y.get('capex'))} of investment." if free >= 0 else
            f"Investment of {m(y.get('capex'))} took free cash flow to {m(free)}" + (", negative for the second year running." if level == "problem" else "."))
    if prev:
        now, was = cycle(y), cycle(prev)
        for key, name, slow in (("receivables", "Customer payments", "Customers took {a:.0f} days to pay, against {b:.0f} last year."),
                                ("inventory", "Inventory", "Inventory sat for {a:.0f} days, against {b:.0f} last year."),
                                ("payables", "Supplier payments", "It took {a:.0f} days to pay suppliers, against {b:.0f} last year.")):
            a, b = now[key], was[key]
            if a is None or not b:
                continue
            up, more = a / b - 1, a - b
            if key == "payables":
                level = "watch" if up > 0.2 and more > 7 else "ok"
            else:
                level = "problem" if up > 0.25 and more > 10 else "watch" if up > 0.1 and more > 3 else "ok"
            text = slow.format(a=a, b=b)
            if key == "payables" and level == "watch":
                text += " Paying later helps cash for now, but it can't go on forever."
            add(name, level, text)
    cash, due = liquid(y), y.get("debt_due")
    if cash is not None:
        if due:
            cover = cash / due
            level = "ok" if cover >= 1.2 else "watch" if cover >= 0.6 or (free or 0) > due else "problem"
            add("Debt due within a year", level, f"{m(due)} is due within a year, with {m(cash)} of cash and short-term investments on hand.")
        else:
            add("Debt due within a year", "ok", f"No debt due within a year was reported. Cash and short-term investments are {m(cash)}.")
        if free is not None and free < 0:
            run = cash / -free
            add("Months of cash", "problem" if run < 1 else "watch" if run < 2 else "ok", f"At this year's pace, {m(cash)} would last about {run * 12:.0f} months without new funding.")
    op, interest = y.get("operating_income"), y.get("interest")
    if op is not None and interest and interest > 0:
        cover = op / interest
        add("Interest", "problem" if cover < 1.5 else "watch" if cover < 3 else "ok",
            f"Operating income covers interest {cover:.1f} times." if op > 0 else f"Operating income was negative, with {m(interest)} of interest to pay.")
    paid = (y.get("dividends") or 0) + (y.get("buybacks") or 0)
    if free is not None and paid and ni is not None:
        add("Payouts to shareholders", "watch" if paid > max(free, 0) * 1.05 else "ok",
            f"{m(paid)} went to shareholders, against free cash flow of {m(free)}.")
    return out


def ahead(y: Year) -> dict | None:
    """What is left if next year repeats this one and debt due is repaid."""
    cash, free = liquid(y), fcf(y)
    if cash is None or free is None:
        return None
    due = y.get("debt_due") or 0
    return {"start": cash, "free": free, "due": due, "end": cash + free - due}


def verdict(years: list[Year], found: list[dict]) -> dict:
    y = years[-1]
    m = lambda v: money(v, y.currency)
    ni, cfo, free, next_ = y.get("net_income"), y.get("cfo"), fcf(y), ahead(y)
    bad, watch = (sum(s["level"] == k for s in found) for k in ("problem", "watch"))
    if ni is None or cfo is None:
        return {"key": "unknown", "title": "Not enough data", "text": "The filing doesn't report profit and operating cash flow in a form this app can read."}
    if ni <= 0:
        return {"key": "loss", "title": "Losing money", "text": f"The company lost {m(-ni)}, so the question isn't whether profit becomes cash, but how long the cash lasts."}
    if cfo < 0:
        return {"key": "short", "title": "Profitable, but short of cash",
                "text": f"It reported {m(ni)} of profit, yet its operations used {m(-cfo)} of cash. {cause(y)}"}
    if free is not None and free < 0 and next_ and next_["end"] < 0:
        return {"key": "short", "title": "Profitable, but short of cash",
                "text": f"It reported {m(ni)} of profit, but after investment it used {m(-free)} of cash, and what it holds doesn't cover another year like this one plus {m(next_['due'])} of debt coming due."}
    if next_ and next_["end"] < 0:
        return {"key": "lean", "title": "Profitable, but leaning on lenders",
                "text": f"Operations bring in cash, but {m(next_['due'])} of debt falls due within a year and cash on hand doesn't cover it. Many healthy companies simply renew such debt. The question is whether lenders will."}
    if bad or watch >= 3 or cfo / ni < 0.8:
        return {"key": "lag", "title": "Profitable, but cash is lagging",
                "text": f"{m(ni)} of profit became {m(cfo)} of cash from operations. The signs below show where it is slipping."}
    return {"key": "fine", "title": "The cash backs up the profit",
            "text": f"{m(ni)} of profit came with {m(cfo)} of cash from operations" + (f" and {m(free)} left after investment." if free is not None else ".")}


def cause(y: Year) -> str:
    """The biggest reason operations brought in less cash than profit."""
    m = lambda v: money(v, y.currency)
    drags = [(-(y.get("receivables_up") or 0), "customers owing it {v} more"), (-(y.get("inventory_up") or 0), "{v} more tied up in inventory"),
             (y.get("payables_up") or 0, "paying {v} more to suppliers than it was billed")]
    size, text = min(drags)
    gap = y.get("net_income") - y.get("cfo")
    if size >= 0 or -size < gap * 0.25:
        return "No single line explains it, so read the cash flow statement for one-off items."
    return f"The biggest single reason is {text.format(v=m(-size))}."


def levers(y: Year) -> dict:
    """Cash released by each day of faster collection, leaner stock or later payment."""
    per = lambda k: y.get(k) / y.days if y.get(k) and y.get(k) > 0 else None
    c = cycle(y)
    return {"receivables": {"day": per("revenue"), "now": c["receivables"]}, "inventory": {"day": per("cogs"), "now": c["inventory"]},
            "payables": {"day": per("cogs"), "now": c["payables"]}}
