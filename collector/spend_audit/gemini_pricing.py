"""Google Gemini API list prices, $ per million tokens (Standard tier, prompts up to 200K tokens).

Source: https://aistudio.google.com/docs/pricing (ai.google.dev/gemini-api/docs/pricing redirects there),
fetched 2026-11-10; Argon-to-Carbon reroute (2026-12-15) added 2026-12-09 from the Gemini deprecations page; Gemini 4 Hydrogen added 2026-11-12, Gemini 4 Neon 2026-11-19. Re-check before quoting numbers to a customer.

Gemini caching works differently from Claude's: there's no write premium yet (writes are billed as input; Gemini 4 writes cost 1.25x input from 2027-01-12, see CACHE_WRITE_CHANGE), cached
reads are billed at the "context caching" price, and explicit caches add a storage fee per hour that usage
exports report as its own line. Batch and Flex are half the Standard price; Priority is 1.8x.

Not modelled: prompts over 200K tokens on the Pro models (about 2x input), audio and video input rates, and
per-image or per-minute prices. A billing export already carries Google's own cost, so the Gemini audit reads
dollars from the file and uses these prices only to compare models.
"""

PRICING_SOURCE = "aistudio.google.com/docs/pricing, Gemini 4 Argon, Carbon and Hydrogen checked 2026-12-10, the rest fetched 2026-11-19"

# model id prefix -> (input, cache write, cache write, cached input, output); writes equal input on Gemini
PRICES = {
    "gemini-4-neon": (3.00, 3.00, 3.00, 0.15, 15.00),
    "gemini-robotics-er-2": (1.00, 1.00, 1.00, 0.10, 5.00),        # GA 2026-11-19, paid tier only, 1M context, implicit caching only
    "gemini-4-carbon": (4.00, 4.00, 4.00, 0.20, 20.00),     # doubled on 2026-12-01; confirmed on the pricing page 2026-12-10
    "gemini-4-argon": (4.00, 4.00, 4.00, 0.20, 20.00),
    "gemini-4-hydrogen": (1.50, 1.50, 1.50, 0.075, 7.50),     # GA 2026-11-12, 1M context, coding and agents; no price change announced
    "gemini-3.8-flash": (0.75, 0.75, 0.75, 0.075, 3.75),
    "gemini-3.6-flash": (0.75, 0.75, 0.75, 0.075, 3.75),
    "gemini-3.5-flash-lite": (0.30, 0.30, 0.30, 0.03, 2.50),
    "gemini-3.1-flash-lite": (0.25, 0.25, 0.25, 0.025, 1.50),
    "gemini-3.1-pro-preview": (2.00, 2.00, 2.00, 0.20, 12.00),
    "gemini-3-flash-preview": (0.50, 0.50, 0.50, 0.05, 3.00),
    "gemini-2.5-pro": (1.25, 1.25, 1.25, 0.125, 10.00),
    "gemini-2.5-flash": (0.30, 0.30, 0.30, 0.03, 2.50),
    "gemini-2.5-flash-lite": (0.10, 0.10, 0.10, 0.01, 0.40),
}

DISPLAY = {
    "gemini-4-neon": "Gemini 4 Neon", "gemini-robotics-er-2": "Gemini Robotics-ER 2", "gemini-4-carbon": "Gemini 4 Carbon", "gemini-4-argon": "Gemini 4 Argon", "gemini-4-hydrogen": "Gemini 4 Hydrogen",
    "gemini-3.8-flash": "Gemini 3.8 Flash", "gemini-3.6-flash": "Gemini 3.6 Flash",
    "gemini-3.5-flash-lite": "Gemini 3.5 Flash-Lite", "gemini-3.1-flash-lite": "Gemini 3.1 Flash-Lite",
    "gemini-3.1-pro-preview": "Gemini 3.1 Pro", "gemini-3-flash-preview": "Gemini 3 Flash",
    # Gemma 4 launched on the Gemini API 2026-11; Google lists no price yet, so these are named but not priced (the billing export carries the dollars)
    "gemma-4-31b-it": "Gemma 4 31B", "gemma-4-26b-a4b-it": "Gemma 4 26B A4B", "gemma-3n-e4b-it": "Gemma 3n E4B", "gemma-3-27b-it": "Gemma 3 27B",
    "gemini-other": "Other Gemini API usage", "lyria-3": "Lyria 3 (music)", "gemini-decision-1": "Gemini Decision 1",
    "gemini-2.5-pro": "Gemini 2.5 Pro", "gemini-2.5-flash": "Gemini 2.5 Flash", "gemini-2.5-flash-lite": "Gemini 2.5 Flash-Lite",
}

# Price changes Google has announced: model -> (date, new input, new output). The audit warns before they land.
SCHEDULED = {
    "gemini-3.8-flash": ("2027-01-01", 1.50, 7.50),
    "gemini-3.6-flash": ("2027-01-01", 1.50, 7.50),
}

# Cache-write premium Google announced: (date, multiple of the input rate, model prefix). Until then writes bill as input.
# The billing export doesn't split writes from input, so the audit warns with a ceiling instead of a sized rise.
CACHE_WRITE_CHANGE = ("2027-01-12", 1.25, "gemini-4-")

# Models Google is moving off: model -> (date, what happens[, the step to take]); the optional third item replaces the default "pin a current model" step
RETIRING = {
    "gemini-4-argon": ("2026-12-15", "requests automatically route to Gemini 4 Carbon, billed at Carbon rates",
                       "Nothing breaks, but the model behind your requests changes: re-run your evals on Gemini 4 Carbon before then. Contributor Tier eligibility does not carry over to Carbon, so manage it separately"),
    "gemini-2.5-pro": ("2026-12-01", "requests start routing to Gemini 3.8 Flash"),
    "gemini-2.5-flash": ("2026-12-01", "requests start routing to Gemini 3.5 Flash-Lite"),
    "gemini-3.1-flash-tts-preview": ("2026-12-18", "it shuts down; move to Gemini 3.8 Flash TTS"),
    "gemini-3.1-flash-lite": ("2027-05-07", "it shuts down; move to Gemini 3.5 Flash-Lite"),
}

# A cheaper Gemini model to try for routine work. Only a suggestion: it trades capability for cost and needs an eval.
CHEAPER = {
    "gemini-4-neon": "gemini-4-hydrogen",
    "gemini-4-carbon": "gemini-4-hydrogen", "gemini-4-argon": "gemini-4-hydrogen", "gemini-3.1-pro-preview": "gemini-4-hydrogen",
    "gemini-4-hydrogen": "gemini-3.8-flash",
    "gemini-2.5-pro": "gemini-3.8-flash", "gemini-3.8-flash": "gemini-3.5-flash-lite", "gemini-3.6-flash": "gemini-3.5-flash-lite",
}
