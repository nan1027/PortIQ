SEED = 42
CLIENT_COUNT = 50
MONTHS = 24
INITIAL_CAPITAL = 100_000.0
TOLERANCE = 1e-8

ASSETS = {
    "EQ_INDEX": {"class": "equity", "annual_return": 0.075, "annual_vol": 0.16},
    "EQ_TECH":  {"class": "equity", "annual_return": 0.095, "annual_vol": 0.24},
    "EQ_VALUE": {"class": "equity", "annual_return": 0.065, "annual_vol": 0.14},
    "EQ_INTL":  {"class": "equity", "annual_return": 0.070, "annual_vol": 0.18},
    "BOND_GOV": {"class": "bond",   "annual_return": 0.040, "annual_vol": 0.045},
    "BOND_CORP":{"class": "bond",   "annual_return": 0.050, "annual_vol": 0.065},
    "GOLD":     {"class": "gold",   "annual_return": 0.045, "annual_vol": 0.13},
    "REIT":     {"class": "reit",   "annual_return": 0.060, "annual_vol": 0.17},
    "CASH":     {"class": "cash",   "annual_return": 0.025, "annual_vol": 0.005},
    "COMMOD":   {"class": "commodity", "annual_return": 0.035, "annual_vol": 0.20},
}

PROFILES = {
    "conservative": {"equity_cap": 0.30, "single_asset_cap": 0.35,
                     "target": {"EQ_INDEX": .15, "EQ_VALUE": .10, "BOND_GOV": .35,
                                "BOND_CORP": .15, "GOLD": .05, "CASH": .15, "REIT": .05}},
    "moderate": {"equity_cap": 0.60, "single_asset_cap": 0.35,
                 "target": {"EQ_INDEX": .25, "EQ_VALUE": .10, "EQ_INTL": .10,
                            "BOND_GOV": .20, "BOND_CORP": .10, "GOLD": .05,
                            "CASH": .10, "REIT": .10}},
    "aggressive": {"equity_cap": 0.85, "single_asset_cap": 0.40,
                   "target": {"EQ_INDEX": .30, "EQ_TECH": .20, "EQ_VALUE": .10,
                              "EQ_INTL": .15, "BOND_GOV": .05, "GOLD": .05,
                              "CASH": .05, "REIT": .10}},
    "income": {"equity_cap": 0.40, "single_asset_cap": 0.35,
               "target": {"EQ_INDEX": .15, "BOND_GOV": .35, "BOND_CORP": .25,
                          "GOLD": .05, "CASH": .10, "REIT": .10}},
}

# Trading fee charged on one-way traded notional (10 basis points).
TRANSACTION_COST_RATE = 0.001
