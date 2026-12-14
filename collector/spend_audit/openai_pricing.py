"""OpenAI list prices, $ per million tokens (standard tier, short context).

Source: https://developers.openai.com/api/docs/pricing (fetched 2026-10-15; platform.openai.com/docs/pricing
redirects there). Cache rules: https://developers.openai.com/api/docs/guides/prompt-caching (same date).
Re-check both before quoting numbers to a customer.

Not visible in usage data, so not modelled: long-context requests (2x input, 1.5x output on the
flagship models), regional/data-residency endpoints (+10%), and per-call tool fees (web search,
file search, containers). The cost report reconciliation picks those up as a billed/list gap.
"""

PRICING_SOURCE = ("developers.openai.com/api/docs/pricing and /api/docs/guides/prompt-caching, "
                  "fetched 2026-10-15")

# model id prefix -> (input, 30m cache write, 12h cache write, cached input, output)
# Cache writes cost 1.25x input on GPT-5.6 and later; earlier models charge no write premium, so the
# write columns equal the input price. The 12h write price isn't published separately; it is
# assumed equal to the 30m write price. Models with no cached price ("-") get no cache discount.
PRICES = {
    "gpt-6.3-astra": (8.0, 10.0, 20.0, 0.40, 40.0),     # added 2026-12-14 from the pricing page; cache-write rates assumed from GPT-6.2 Astra
    "gpt-6.2-astra": (8.0, 10.0, 20.0, 0.40, 40.0),     # re-checked 2026-11-18: 12h writes are 2x input
    "gpt-6.2-sol": (2.0, 2.5, 5.0, 0.10, 10.0),
    "gpt-6.2-astra-law": (8.0, 10.0, 20.0, 0.40, 40.0),  # promotional price, at least through 2026-12-31
    "gpt-6-astra-law": (10.0, 10.0, 10.0, 1.0, 50.0),    # promotional price, at least through 2026-12-31; no cache-write price listed
    # Healthcare configurations: same short-context rates as their base models (checked against the pricing page 2026-11-30); promotional, at least through 2026-12-31
    "gpt-6.2-astra-healthcare": (8.0, 10.0, 20.0, 0.40, 40.0),
    "gpt-6.2-sol-healthcare": (2.0, 2.5, 5.0, 0.10, 10.0),
    "gpt-6-astra-healthcare": (10.0, 10.0, 10.0, 1.0, 50.0),    # no cache-write price listed
    "gpt-6.1-sol-healthcare": (2.0, 2.5, 5.0, 0.10, 10.0),      # no cache-write price listed; the base model's write rate is used
    "gpt-6.3-astra-healthcare": (8.0, 10.0, 20.0, 0.40, 40.0),   # added 2026-12-14; same as GPT-6.3 Astra
    "gpt-6.1-terra-healthcare": (1.0, 1.25, 2.5, 0.05, 5.0),     # added 2026-12-14; same as GPT-6.1 Terra
    "gpt-6-luna-healthcare": (0.10, 0.125, 0.25, 0.01, 0.50),    # added 2026-12-14; same as GPT-6 Luna
    "gpt-6-rosalind": (10.0, 12.5, 25.0, 1.0, 50.0),     # promotional price, at least through 2026-12-31
    "gpt-rosalind-research": (5.0, 5.0, 5.0, 0.50, 25.0),        # added 2026-12-14; short context only, no cache-write price listed
    "gpt-rosalind-discovery": (5.0, 5.0, 5.0, 0.50, 25.0),       # added 2026-12-14; short context only, no cache-write price listed
    "gpt-6-astra": (10.0, 12.5, 25.0, 1.0, 50.0),
    "gpt-6.1-sol": (2.0, 2.5, 5.0, 0.10, 10.0),
    "gpt-6.1-terra": (1.0, 1.25, 2.5, 0.05, 5.0),
    "gpt-6-sol": (2.0, 2.5, 5.0, 0.20, 10.0),
    "gpt-6-luna": (0.10, 0.125, 0.25, 0.01, 0.50),
    "gpt-5.6-sol": (4.0, 5.0, 10.0, 0.40, 20.0),      # promotional price until 2026-11-30 (re-checked 2026-11-18)
    "gpt-5.6-terra": (2.0, 2.5, 5.0, 0.20, 12.0),
    "gpt-5.6-luna": (0.20, 0.25, 0.50, 0.02, 1.20),
    "gpt-5.6-cyber": (12.5, 15.625, 15.625, 1.25, 75.0),
    "gpt-5.5": (5.0, 5.0, 5.0, 0.50, 30.0),
    "gpt-5.5-pro": (30.0, 30.0, 30.0, 30.0, 180.0),
    "gpt-5.4": (2.5, 2.5, 2.5, 0.25, 15.0),
    "gpt-5.4-pro": (30.0, 30.0, 30.0, 30.0, 180.0),
    "gpt-5.4-mini": (0.75, 0.75, 0.75, 0.075, 4.50),
    "gpt-5.4-nano": (0.20, 0.20, 0.20, 0.02, 1.25),
    "gpt-5.3-codex": (1.75, 1.75, 1.75, 0.175, 14.0),
    "gpt-5.2": (1.75, 1.75, 1.75, 0.175, 14.0),
    "gpt-5.2-pro": (21.0, 21.0, 21.0, 21.0, 168.0),
    "gpt-5.1": (1.25, 1.25, 1.25, 0.125, 10.0),
    "gpt-5": (1.25, 1.25, 1.25, 0.125, 10.0),
    "gpt-5-mini": (0.25, 0.25, 0.25, 0.025, 2.0),
    "gpt-5-nano": (0.05, 0.05, 0.05, 0.005, 0.40),
    "gpt-5-pro": (15.0, 15.0, 15.0, 15.0, 120.0),
    "gpt-4.1": (2.0, 2.0, 2.0, 0.50, 8.0),
    "gpt-4.1-mini": (0.40, 0.40, 0.40, 0.10, 1.60),
    "gpt-4.1-nano": (0.10, 0.10, 0.10, 0.025, 0.40),
    "gpt-4o": (2.5, 2.5, 2.5, 1.25, 10.0),
    "gpt-4o-2024-05-13": (5.0, 5.0, 5.0, 5.0, 15.0),
    "gpt-4o-mini": (0.15, 0.15, 0.15, 0.075, 0.60),
    "o4-mini": (1.10, 1.10, 1.10, 0.275, 4.40),
    "o3": (2.0, 2.0, 2.0, 0.50, 8.0),
    "o3-mini": (1.10, 1.10, 1.10, 0.55, 4.40),
    "o3-pro": (20.0, 20.0, 20.0, 20.0, 80.0),
    "o1": (15.0, 15.0, 15.0, 7.50, 60.0),
    "o1-pro": (150.0, 150.0, 150.0, 150.0, 600.0),
    "gpt-4-turbo": (10.0, 10.0, 10.0, 10.0, 30.0),
    "gpt-4": (30.0, 30.0, 30.0, 30.0, 60.0),
    "gpt-3.5-turbo": (0.50, 0.50, 0.50, 0.50, 1.50),
    "gpt-3.5-turbo-1106": (1.0, 1.0, 1.0, 1.0, 2.0),
    "gpt-3.5-turbo-instruct": (1.50, 1.50, 1.50, 1.50, 2.0),
    "chat-latest": (5.0, 5.0, 5.0, 0.50, 30.0),
}

DISPLAY = {
    "gpt-6.2-astra": "GPT-6.2 Astra", "gpt-6.2-sol": "GPT-6.2 Sol", "gpt-6.2-astra-law": "GPT-6.2 Astra for Law",
    "gpt-6-astra-law": "GPT-6 Astra for Law", "gpt-6-rosalind": "GPT-6 Rosalind",
    "gpt-6.3-astra": "GPT-6.3 Astra", "gpt-6.3-astra-healthcare": "GPT-6.3 Astra Healthcare", "gpt-6.1-terra-healthcare": "GPT-6.1 Terra Healthcare",
    "gpt-6-luna-healthcare": "GPT-6 Luna Healthcare", "gpt-rosalind-research": "GPT Rosalind Research", "gpt-rosalind-discovery": "GPT Rosalind Discovery",
    "gpt-6.2-astra-healthcare": "GPT-6.2 Astra Healthcare", "gpt-6.2-sol-healthcare": "GPT-6.2 Sol Healthcare",
    "gpt-6-astra-healthcare": "GPT-6 Astra Healthcare", "gpt-6.1-sol-healthcare": "GPT-6.1 Sol Healthcare",
    "gpt-6-astra": "GPT-6 Astra", "gpt-6.1-sol": "GPT-6.1 Sol", "gpt-6.1-terra": "GPT-6.1 Terra", "gpt-6-sol": "GPT-6 Sol",
    "gpt-6-luna": "GPT-6 Luna", "gpt-5.6-sol": "GPT-5.6 Sol", "gpt-5.6-terra": "GPT-5.6 Terra",
    "gpt-5.6-luna": "GPT-5.6 Luna", "gpt-5.6-cyber": "GPT-5.6 Cyber", "gpt-5.5": "GPT-5.5",
    "gpt-5.5-pro": "GPT-5.5 Pro", "gpt-5.4": "GPT-5.4", "gpt-5.4-pro": "GPT-5.4 Pro",
    "gpt-5.4-mini": "GPT-5.4 mini", "gpt-5.4-nano": "GPT-5.4 nano", "gpt-5.3-codex": "GPT-5.3 Codex",
    "gpt-5.2": "GPT-5.2", "gpt-5.2-pro": "GPT-5.2 Pro", "gpt-5.1": "GPT-5.1", "gpt-5": "GPT-5",
    "gpt-5-mini": "GPT-5 mini", "gpt-5-nano": "GPT-5 nano", "gpt-5-pro": "GPT-5 Pro",
    "gpt-4.1": "GPT-4.1", "gpt-4.1-mini": "GPT-4.1 mini", "gpt-4.1-nano": "GPT-4.1 nano",
    "gpt-4o": "GPT-4o", "gpt-4o-2024-05-13": "GPT-4o (2024-05-13)", "gpt-4o-mini": "GPT-4o mini",
    "o4-mini": "o4-mini", "o3": "o3", "o3-mini": "o3-mini", "o3-pro": "o3-pro", "o1": "o1", "o1-pro": "o1-pro",
    "gpt-4-turbo": "GPT-4 Turbo", "gpt-4": "GPT-4", "gpt-3.5-turbo": "GPT-3.5 Turbo",
    "gpt-3.5-turbo-1106": "GPT-3.5 Turbo (1106)", "gpt-3.5-turbo-instruct": "GPT-3.5 Turbo Instruct",
    "chat-latest": "chat-latest",
}

# Newer model in the same lineup (Astra = most capable, Sol = balanced, Luna = high-volume).
# Listed when the successor is cheaper on at least one price; the analyzer drops a pair when
# the switch wouldn't save money on the route's actual token mix. Still needs a regression check.
SUCCESSOR = {
    "gpt-6-sol": "gpt-6.1-sol", "gpt-5.6-sol": "gpt-6.1-sol", "gpt-5.6-terra": "gpt-6.1-sol",
    "gpt-5.6-luna": "gpt-6-luna", "gpt-5.4": "gpt-6.1-sol", "gpt-5.4-mini": "gpt-6-luna",
    "gpt-5.2": "gpt-6.1-sol", "gpt-5-mini": "gpt-6-luna",
    "gpt-4.1": "gpt-6.1-sol", "gpt-4.1-mini": "gpt-6-luna", "gpt-4.1-nano": "gpt-6-luna",
    "gpt-4o": "gpt-6.1-sol", "gpt-4o-2024-05-13": "gpt-6.1-sol", "gpt-4o-mini": "gpt-6-luna",
    "gpt-4-turbo": "gpt-6.1-sol", "gpt-4": "gpt-6.1-sol",
    "gpt-3.5-turbo": "gpt-6-luna", "gpt-3.5-turbo-1106": "gpt-6-luna",
    "o1": "gpt-6-astra", "o3": "gpt-6.1-sol", "o3-mini": "gpt-6-luna", "o4-mini": "gpt-6-luna",
}

# One tier down. Trades capability for cost and needs an eval.
CHEAPER_TIER = {
    "gpt-6-astra": "gpt-6.1-sol", "gpt-6.1-sol": "gpt-6-luna",
    "gpt-5.5": "gpt-6.1-sol", "gpt-5.5-pro": "gpt-6-astra", "gpt-5.4-pro": "gpt-6-astra",
    "gpt-5.2-pro": "gpt-6-astra", "gpt-5-pro": "gpt-6-astra", "o3-pro": "gpt-6-astra", "o1-pro": "gpt-6-astra",
}

# Cautious low end for a model switch: newer reasoning models can spend a different number of
# reasoning (output) tokens on the same task. This is an allowance, not a published figure.
SWITCH_GROWTH = 1.15

# Usage API service_tier values (normalized, see snapshot.py) -> price multiplier
TIER_MULT = {"standard": 1.0, "batch": 0.5, "flex": 0.5, "fast": 2.0, "ultrafast": 6.0, "window_2h": 0.7, "window_8h": 0.6,
             "private_inference": 1.4}   # OpenAI pricing page 2026-12: Private Inference is a 40% uplift on standard token rates; access is through the account team

# Responses API background completion windows (public beta from 2026-11-17): token rates 30% below Standard
# for 2h and 40% below for 8h, on these models only. They replace Flex, which new models don't support.
WINDOW_MULT = {"2h": 0.7, "8h": 0.6}
WINDOW_MODELS = {"gpt-6.2-astra", "gpt-6.2-sol", "gpt-6.1-terra", "gpt-6-luna"}

# Ultrafast on GPT-6.2 Astra and Sol is 3x standard through 2027-02-28, then 6x from 2027-03-01 (Pacific).
ULTRAFAST_PROMO = {"gpt-6.2-astra": (3.0, "2027-02-28"), "gpt-6.2-sol": (3.0, "2027-02-28")}


def tier_multiplier(tier, fam=None, day=None):
    """Price multiplier for a service tier on a model family; day (YYYY-MM-DD, default today) picks dated promotions."""
    if tier == "ultrafast" and fam in ULTRAFAST_PROMO:
        import datetime
        mult, until = ULTRAFAST_PROMO[fam]
        if (day or datetime.date.today().isoformat()) <= until:
            return mult
    return TIER_MULT.get(tier or "standard", 1.0)
