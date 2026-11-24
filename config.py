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
