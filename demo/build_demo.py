"""Offline demo data.

LULU: real figures from the SEC's API (10-K filings), in $ thousands.
Everything else, including EXMP and the market list, is INVENTED.
"""
import json
import random
from pathlib import Path

OUT = Path(__file__).parent / "data"
RETAIL = [("2020-02-03", "2021-01-31"), ("2021-02-01", "2022-01-30"), ("2022-01-31", "2023-01-29"),
          ("2023-01-30", "2024-01-28"), ("2024-01-29", "2025-02-02"), ("2025-02-03", "2026-02-01")]
CALENDAR = [(f"{y}-01-01", f"{y}-12-31") for y in range(2020, 2026)]
BALANCES = {"InventoryNet", "Assets", "AccountsPayableCurrent", "AccountsReceivableNetCurrent", "LongTermDebtCurrent", "ShortTermBorrowings",
            "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents", "CashAndCashEquivalentsAtCarryingValue"}
LULU = {
    "RevenueFromContractWithCustomerExcludingAssessedTax": [4401879, 6256617, 8110518, 9619278, 10588126, 11102600],
    "GrossProfit": [2463991, 3608565, 4492340, 5609405, 6270811, 6284132],
    "OperatingIncomeLoss": [819986, 1333355, 1328408, 2132676, 2505697, 2210615],
    "NetIncomeLoss": [588913, 975322, 854800, 1550190, 1814616, 1579183],
    "NetCashProvidedByUsedInOperatingActivities": [803336, 1389108, 966463, 2296164, 2272713, 1602477],
    "PaymentsToAcquirePropertyPlantAndEquipment": [229226, 394502, 638657, 651865, 689232, 680802],
    "DepreciationDepletionAndAmortization": [185478, 224206, 291791, 379384, 446524, 496228],
    "PaymentsForRepurchaseOfCommonStock": [63663, 812602, 444001, 558652, 1636879, 1178349],
    "InventoryNet": [647230, 966481, 1447367, 1323602, 1442081, 1700753],
    "Assets": [4185215, 4942478, 5607038, 7091941, 7603292, 8456743],
    "AccountsPayableCurrent": [172246, 289728, 172732, 348441, 271406, 331421],
    # the closing FY2025 balance isn't in the feed, only the change in the year
    "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalentsPeriodIncreaseDecreaseIncludingExchangeRateEffect": [None, None, None, 1089104, -259635, -177134],
    "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents": [1150517, 1259871, 1154867, 2243971, 1984336, None],
}
EXMP = {
    "Revenues": [412000, 468000, 551000, 664000, 802000, 957000],
    "CostOfRevenue": [296000, 336000, 396000, 478000, 579000, 692000],
    "OperatingIncomeLoss": [31000, 36000, 43000, 53000, 64000, 77000],
    "InterestExpense": [3000, 3400, 4600, 7800, 12900, 19800],
    "NetIncomeLoss": [21000, 24600, 28900, 34200, 38600, 43100],
    "NetCashProvidedByUsedInOperatingActivities": [26000, 25100, 17800, 6900, -8400, -31200],
    "PaymentsToAcquirePropertyPlantAndEquipment": [9000, 11000, 13500, 17000, 21000, 24500],
    "DepreciationAndAmortization": [8800, 9700, 11200, 13300, 16100, 19400],
    "ShareBasedCompensation": [1200, 1400, 1700, 2100, 2600, 3000],
    "IncreaseDecreaseInAccountsReceivable": [4100, 8800, 17900, 29500, 41000, 58600],
    "IncreaseDecreaseInInventories": [3300, 6100, 11900, 20600, 31400, 47800],
    "IncreaseDecreaseInAccountsPayable": [2400, 4300, 5800, 7400, 6700, 9700],
    "PaymentsOfDividendsCommonStock": [5000, 5000, 6000, 6000, 7000, 7000],
    "AccountsReceivableNetCurrent": [51000, 59800, 77700, 107200, 148200, 206800],
    "InventoryNet": [48000, 54100, 66000, 86600, 118000, 165800],
    "AccountsPayableCurrent": [38000, 42300, 48100, 55500, 62200, 71900],
    "LongTermDebtCurrent": [6000, 6000, 9000, 14000, 28000, 52000],
    "ShortTermBorrowings": [0, 0, 5000, 18000, 35000, 60000],
    "CashAndCashEquivalentsAtCarryingValue": [58000, 64000, 61000, 55000, 47000, 38000],
    "Assets": [260000, 290000, 350000, 430000, 540000, 690000],
}


def facts(name, table, periods, accn):
    gaap = {}
    for tag, vals in table.items():
        rows = []
        for (start, end), v in zip(periods, vals):
            if v is None:
                continue
            fy = int(start[:4])
            row = {"end": end, "val": v * 1000, "accn": f"{accn}-{fy - 1999}-000001", "fy": fy, "form": "10-K", "filed": f"{fy + 1}-03-17"}
            rows.append(row if tag in BALANCES else {**row, "start": start})
        gaap[tag] = {"units": {"USD": rows}}
    return {"entityName": name, "facts": {"us-gaap": gaap}}


def write(name, data):
    (OUT / f"{name}.json").write_text(json.dumps(data))


OUT.mkdir(exist_ok=True)
tick = {"LULU": {"cik": 1397187, "name": "lululemon athletica inc."}, "EXMP": {"cik": 1, "name": "Example Supply Co. (invented)"}}
write("facts-1397187", facts("lululemon athletica inc.", LULU, RETAIL, "0001397187"))
write("facts-1", facts("Example Supply Co. (invented)", EXMP, CALENDAR, "0000000001"))

rng = random.Random(4)
words = "Harbor Cedar Summit Prairie Granite Willow Beacon Copper Maple Falcon Juniper Orchard Canyon Lantern Meadow Pioneer Quarry Raven Sable Timber".split()
kinds = "Homes Supply Systems Foods Motors Energy Health Logistics Tools Materials".split()
frames = {k: [] for k in ("NetIncomeLoss-CY2025", "NetCashProvidedByUsedInOperatingActivities-CY2025", "PaymentsToAcquirePropertyPlantAndEquipment-CY2025",
                          "IncreaseDecreaseInAccountsReceivable-CY2025", "IncreaseDecreaseInInventories-CY2025", "NetIncomeLoss-CY2024",
                          "NetCashProvidedByUsedInOperatingActivities-CY2024")}
people = [(1, *(EXMP[t][-1] * 1000 for t in ("NetIncomeLoss", "NetCashProvidedByUsedInOperatingActivities", "PaymentsToAcquirePropertyPlantAndEquipment",
                                               "IncreaseDecreaseInAccountsReceivable", "IncreaseDecreaseInInventories")), 38.6e6, -8.4e6)]
for i in range(60):
    cik = 100 + i
    tick[f"INV{i + 1}"] = {"cik": cik, "name": f"{words[i % 20]} {kinds[(i * 7) % 10]} (invented)"}
    ni = rng.uniform(6, 320) * 1e6
    cfo = ni * rng.choice([1.3, 1.1, 0.9, 1.5, 0.4, -0.4, -1.1, 0.7])
    ar, inv = (max(0, ni - cfo) * rng.uniform(0, 0.9) for _ in range(2))
    people.append((cik, ni, cfo, abs(ni) * rng.uniform(0.2, 1.4), ar, inv, ni * 0.9, cfo * rng.choice([1, 1, -1])))
for cik, ni, cfo, capex, ar, inv, ni0, cfo0 in people:
    for k, v, end in zip(frames, (ni, cfo, capex, ar, inv, ni0, cfo0), ["2025-12-31"] * 5 + ["2024-12-31"] * 2):
        frames[k].append({"cik": cik, "end": end, "val": round(v)})
for k, rows in frames.items():
    write(f"frame-{k}", rows)
write("tickers", tick)
