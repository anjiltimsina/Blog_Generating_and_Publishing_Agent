"""Rough cost of a run from public list prices (USD per 1M tokens: input, output).
Only for models with a known price; others show "price unknown". Prices change:
update this table now and then. Checked 16 December 2026."""

PRICES: dict[tuple[str, str], tuple[float, float]] = {
    ("cerebras", "gpt-oss-120b"): (0.35, 0.75),
    ("cerebras", "qwen-3.8-27b"): (0.99, 1.49),
    ("gemini", "gemini-3.6-flash"): (1.50, 7.50),
    ("gemini", "gemini-3.7-flash"): (1.50, 7.50),  # standard price; an introductory discount runs to 31 Dec 2026
    ("gemini", "gemini-3.8-flash"): (1.50, 7.50),  # same
    ("gemini", "gemini-3.1-flash-lite"): (0.25, 1.50),
    ("gemini", "gemini-3.1-pro-preview"): (2.00, 12.00),  # prompts up to 200k tokens
    ("openai", "gpt-5-mini"): (0.25, 2.00),
}


def price_of(provider: str, model: str) -> tuple[float, float] | None:
    model = model.removeprefix("models/")
    if (provider, model) in PRICES:
        return PRICES[(provider, model)]
    # dated snapshots such as gpt-5-mini-2025-08-07 cost the same as their base model
    for (p, base), price in PRICES.items():
        if p == provider and model.startswith(base + "-"):
            return price
    return None


def cost_usd(provider: str, model: str, input_tokens: int, output_tokens: int) -> float | None:
    price = price_of(provider, model)
    if price is None:
        return None
    return (input_tokens * price[0] + output_tokens * price[1]) / 1_000_000