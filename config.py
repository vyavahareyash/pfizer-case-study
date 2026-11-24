"""Every policy number the rules use, with where it comes from. Rules live in agent/rules.py."""

# Claim windows, CO-POL-014 §5.2 (Doc 02 p.3). v4.0 narrowed the post-expiry window from 180 to 90 days.
NEAR_EXPIRY_DAYS_BEFORE = (
    90  # near expiry: from 90 days before expiry to the expiry date
)
EXPIRED_DAYS_AFTER = 90  # expired: up to 90 days after expiry; later claims are "not accepted under any circumstances"
TRANSIT_CLAIM_DAYS = (
    7  # breakage in transit / short supply: within 7 days of the invoice
)

NEAR_EXPIRY = "Near expiry"
EXPIRED = "Expired"
TRANSIT_TYPES = {"Breakage in transit", "Short supply"}

# Part B, allocation. C&F agreement Doc 03 p.3 unless marked otherwise.
TOPUP_MONTHS = (
    2.0  # "The Agent's stock is topped up to two months of its allocated volume"
)
SHIPMENT_CAP_MONTHS = (
    1.2  # "one shipment does not exceed 1.2 months of allocated volume"
)
BLOCK_DAYS_BEFORE_EXPIRY = (
    60  # "Stock with less than 60 days to expiry is blocked and must not be picked"
)
RETURN_LEAD_DAYS = 14  # "A typical return takes 10 to 14 days"; upper end so moved stock arrives pickable
SHORT_COVER_MONTHS = 0.5  # pilot threshold, not policy: below half a month of cover counts as short (nb07)
STRANDED_SNAPSHOTS = (
    3  # pilot rule (nb03 D-04): qty unchanged across three monthly snapshots
)

# Part C, schemes. Trade terms policy Doc 02 unless marked otherwise.
SCHEME_CAP_PCT = 3.0  # p.2: free goods at PTS in a quarter "must not exceed 3% of the quarter's primary sales value"
SCHEME_MIN_ORDER_MULTIPLE = (
    1.5  # p.5: minimum order is "1.5 times the stockist's average monthly purchase"
)
SCHEME_HISTORY_MONTHS = 3  # p.5: "over the previous three months"
SCHEME_FREE_PER_PACK = {
    "A": 2 / 10,
    "B": 1 / 10,
}  # circular tiers 10+2 and 10+1 (nb02 S-02)

# Run record: list prices per million tokens (input, output), from the architecture note §5. Check the
# provider's current price before quoting; the run record says so.
MODEL_PRICE_USD_PER_M = {"openai/gpt-4o-mini": (0.15, 0.60)}
USD_INR = 88.0  # assumption for showing ₹; not from the data pack
