"""Rough cost of a run from public list prices. Only for models with a known price; others
show "price unknown". Prices change: update these tables now and then. Checked 17 December 2026."""

# USD per 1M tokens: (input, output)
PRICES: dict[tuple[str, str], tuple[float, float]] = {
    ("anthropic", "claude-fable-5-2"): (8.00, 40.00),
    ("anthropic", "claude-fable-5-1"): (10.00, 50.00),
    ("anthropic", "claude-fable-5"): (10.00, 50.00),
    ("anthropic", "claude-opus-5-5"): (4.00, 20.00),
    ("anthropic", "claude-opus-5"): (5.00, 25.00),
    ("anthropic", "claude-opus-4-8"): (5.00, 25.00),
    ("anthropic", "claude-opus-4-7"): (5.00, 25.00),
    ("anthropic", "claude-opus-4-6"): (5.00, 25.00),
    ("anthropic", "claude-opus-4-5"): (5.00, 25.00),
    ("anthropic", "claude-sonnet-5-5"): (2.00, 10.00),
    ("anthropic", "claude-sonnet-5"): (2.00, 10.00),
    ("anthropic", "claude-sonnet-4-6"): (3.00, 15.00),
    ("anthropic", "claude-haiku-5-5"): (0.10, 0.50),  # prompts up to 100k tokens, which a blog stays under
    ("anthropic", "claude-haiku-4-5"): (1.00, 5.00),
    ("cerebras", "gpt-oss-120b"): (0.35, 0.75),
    ("cerebras", "qwen-3.8-27b"): (0.99, 1.49),
    ("gemini", "gemini-3.6-flash"): (1.50, 7.50),
    ("gemini", "gemini-3.7-flash"): (1.50, 7.50),  # standard price; an introductory discount runs to 31 Dec 2026
    ("gemini", "gemini-3.8-flash"): (1.50, 7.50),  # same
    ("gemini", "gemini-3.1-flash-lite"): (0.25, 1.50),
    ("gemini", "gemini-3.1-pro-preview"): (2.00, 12.00),  # prompts up to 200k tokens
    ("openai", "gpt-5-mini"): (0.25, 2.00),
}

# USD per 1024x1024 picture (OpenAI at medium quality, which is what the agent asks for)
IMAGE_PRICES: dict[tuple[str, str], float] = {
    ("openai", "gpt-image-2"): 0.053,
    ("openai", "gpt-image-1.5"): 0.034,
    ("openai", "gpt-image-1-mini"): 0.011,
    ("openai", "gpt-image-1"): 0.042,
    ("openai", "dall-e-3"): 0.04,
    ("gemini", "gemini-nano-banana-2.1"): 0.0336,
    ("gemini", "gemini-3.1-flash-lite-image"): 0.0336,
    ("gemini", "gemini-3.1-flash-image"): 0.067,
    ("gemini", "gemini-3-pro-image"): 0.134,
    ("gemini", "gemini-2.5-flash-image"): 0.039,
}


def _lookup(table: dict, provider: str, model: str):
    model = model.removeprefix("models/")
    if (provider, model) in table:
        return table[(provider, model)]
    # dated or preview versions (gpt-5-mini-2025-08-07, ...-image-preview) cost the same as
    # their base model; the longest matching base wins, so gpt-image-1-mini isn't gpt-image-1
    matches = [(base, price) for (p, base), price in table.items() if p == provider and model.startswith(base + "-")]
    return max(matches, key=lambda m: len(m[0]))[1] if matches else None


def price_of(provider: str, model: str) -> tuple[float, float] | None:
    return _lookup(PRICES, provider, model)


def cost_usd(provider: str, model: str, input_tokens: int, output_tokens: int) -> float | None:
    price = price_of(provider, model)
    if price is None:
        return None
    return (input_tokens * price[0] + output_tokens * price[1]) / 1_000_000


def image_cost_usd(provider: str, model: str, count: int) -> float | None:
    price = _lookup(IMAGE_PRICES, provider, model)
    return None if price is None else price * count