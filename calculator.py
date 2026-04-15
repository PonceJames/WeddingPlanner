MARGIN = 1.20


def apply_margin(cost: float) -> float:
    """Returns sale price with 20% margin applied."""
    return round(cost * MARGIN, 2)


def build_price_table(items: list[dict]) -> list[dict]:
    """
    Accepts: [{"item": "Flowers", "cost": 500.00}, ...]
    Returns: [{"item": "Flowers", "cost": 500.00, "sale_price": 600.00}, ...]
    """
    return [
        {
            "item": row["item"],
            "cost": round(row["cost"], 2),
            "sale_price": apply_margin(row["cost"]),
        }
        for row in items
    ]
