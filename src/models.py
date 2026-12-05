from dataclasses import dataclass, field

@dataclass
class Client:
    client_id: str
    profile: str
    prohibited_assets: set[str] = field(default_factory=set)

@dataclass
class Portfolio:
    client_id: str
    cash: float
    holdings: dict[str, float] = field(default_factory=dict)

    @property
    def total_value(self) -> float:
        return self.cash + sum(self.holdings.values())

    def weights(self) -> dict[str, float]:
        total = self.total_value
        if total <= 0:
            return {"CASH": 1.0}
        result = {asset: value / total for asset, value in self.holdings.items()}
        result["CASH"] = self.cash / total
        return result
