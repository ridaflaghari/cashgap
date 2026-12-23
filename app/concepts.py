"""Line items and the XBRL tags companies use for them. Tried in order, year by year."""

FLOW = {
    "revenue": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "RevenueFromContractWithCustomerIncludingAssessedTax",
                "SalesRevenueNet", "SalesRevenueGoodsNet", "RegulatedAndUnregulatedOperatingRevenue", "Revenue", "RevenueFromContractsWithCustomers"],
    "cogs": ["CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold",
             "CostOfGoodsAndServiceExcludingDepreciationDepletionAndAmortization", "CostOfSales"],
    "gross_profit": ["GrossProfit"],
    "operating_income": ["OperatingIncomeLoss", "ProfitLossFromOperatingActivities"],
    "net_income": ["NetIncomeLoss", "ProfitLossAttributableToOwnersOfParent", "ProfitLoss"],
    "interest": ["InterestExpense", "InterestExpenseNonoperating", "InterestExpenseDebt", "InterestPaidNet"],
    "cfo": ["NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations",
            "CashFlowsFromUsedInOperatingActivities"],
    "capex": ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets", "PaymentsForCapitalImprovements",
              "PaymentsToAcquireMachineryAndEquipment", "PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities"],
    "depreciation": ["DepreciationDepletionAndAmortization", "DepreciationAndAmortization", "DepreciationAmortizationAndAccretionNet",
                     "DepreciationAmortizationAndOther"],
    "stock_pay": ["ShareBasedCompensation"],
    # Positive means the balance grew: that uses cash for receivables and stock, and saves it for payables
    "receivables_up": ["IncreaseDecreaseInAccountsReceivable", "IncreaseDecreaseInReceivables", "IncreaseDecreaseInAccountsAndOtherReceivables"],
    "inventory_up": ["IncreaseDecreaseInInventories", "IncreaseDecreaseInRetailRelatedInventories"],
    "payables_up": ["IncreaseDecreaseInAccountsPayable", "IncreaseDecreaseInAccountsPayableAndAccruedLiabilities", "IncreaseDecreaseInAccountsPayableTrade"],
    "dividends": ["PaymentsOfDividendsCommonStock", "PaymentsOfDividends", "PaymentsOfOrdinaryDividends"],
    "buybacks": ["PaymentsForRepurchaseOfCommonStock"],
    "cash_change": ["CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalentsPeriodIncreaseDecreaseIncludingExchangeRateEffect",
                    "CashAndCashEquivalentsPeriodIncreaseDecrease"],
}

BALANCE = {
    "receivables": ["AccountsReceivableNetCurrent", "ReceivablesNetCurrent", "AccountsNotesAndLoansReceivableNetCurrent",
                    "TradeAndOtherCurrentReceivables", "CurrentTradeReceivables"],
    "inventory": ["InventoryNet", "RetailRelatedInventoryMerchandise", "InventoryFinishedGoodsNetOfReserves", "Inventories"],
    "payables": ["AccountsPayableCurrent", "AccountsPayableTradeCurrent", "AccountsPayableAndAccruedLiabilitiesCurrent", "TradeAndOtherCurrentPayables"],
    "cash": ["CashAndCashEquivalentsAtCarryingValue", "Cash", "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents", "CashAndCashEquivalents"],
    "investments": ["ShortTermInvestments", "MarketableSecuritiesCurrent", "AvailableForSaleSecuritiesDebtSecuritiesCurrent"],
    "debt_due": ["DebtCurrent"],
    "assets": ["Assets"],
}

# Every part is optional here, unlike a split income statement line: a company
# without commercial paper simply doesn't report any.
DEBT_PARTS = [["LongTermDebtCurrent", "LongTermDebtAndCapitalLeaseObligationsCurrent"], ["ShortTermBorrowings"], ["CommercialPaper"]]
SUMS: dict[str, list[str]] = {}
EXTRAS = {"PaymentsForCapitalImprovements": "PaymentsToAcquireSoftware"}

ALL_TAGS = ({t for g in (FLOW, BALANCE) for tags in g.values() for t in tags} | {t for p in DEBT_PARTS for t in p} | set(EXTRAS.values()))
