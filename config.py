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

# The policy words behind each check, shown under it on screen. Keyed by check name; each quote is copied
# word for word from the PDF page given (tests/test_policy.py checks every one against the PDF text).
_POL, _SOP = "02", "03"  # CO-POL-014 trade terms policy; C&F agreement and SOP
# Document titles as printed on page 1, so the screen names the document rather than "Doc 02".
POLICY_DOCS = {
    "02": "Trade Terms, Schemes and Returns Policy (CO-POL-014 v4.2)",
    "03": "Carrying and Forwarding Agency Agreement",
    "04": "Project Sankalp: Stakeholder Interview Notes",
}
POLICY_QUOTES = {
    "window": [
        (
            _POL,
            3,
            "5.2 Claim types and windows",
            "Near expiry Stock that will expire within 90 days From 90 days before expiry to the expiry date",
        ),
        (
            _POL,
            3,
            "5.2 Claim types and windows",
            "Expired Stock past its expiry date From the expiry date to 90 days after expiry",
        ),
        (
            _POL,
            3,
            "5.2 Claim types and windows",
            "Breakage in transit Damage found on receipt Within 7 days of the invoice",
        ),
        (
            _POL,
            3,
            "5.2 Claim types and windows",
            "Short supply Fewer packs received than invoiced Within 7 days of the invoice",
        ),
        (
            _POL,
            3,
            "5.2 Claim types and windows",
            "A claim received outside its window is rejected. Claims dated more than 90 days after the expiry date are not accepted under any circumstances.",
        ),
    ],
    "quantity": [
        (
            _POL,
            3,
            "5.5 Quantity limit",
            "The quantity claimed for a batch must not exceed the packs of that batch that Pfizer invoiced to that stockist, including free packs.",
        ),
    ],
    "earlier_claims": [
        (
            _POL,
            4,
            "5.6 Verification and settlement",
            "Check for an earlier claim on the same stockist and batch C&F agent During verification",
        ),
    ],
    "invoice": [
        (
            _POL,
            3,
            "5.3 What a valid claim contains",
            "The original Pfizer invoice number on which the stock was supplied.",
        ),
        (
            _POL,
            3,
            "5.4 Claims without an invoice reference",
            "Where the stockist cannot quote the original invoice, the C&F may verify the claim against the stockist's purchase ledger for that batch, with written approval from the Area Manager.",
        ),
    ],
    **{
        check: [
            (
                _SOP,
                3,
                "2.2 How replenishment works",
                "The Agent's stock is topped up to two months of its allocated volume, and one shipment does not exceed 1.2 months of allocated volume.",
            )
        ]
        for check in ("sender_long", "source", "shipment_size")
    },
    "pickable_on_arrival": [
        (
            _SOP,
            3,
            "2.3 Picking and dispatch",
            "Stock with less than 60 days to expiry is blocked and must not be picked.",
        ),
    ],
    "route": [
        (
            _SOP,
            3,
            "2.5 Transfers between locations",
            "Stock may not be sent directly from one Agent to another. Where an Agent holds stock in excess of its needs, the Regional Distribution Manager may request a return to the CDC. The request needs the approval of the Head of Supply Chain. The Company bears the freight. A typical return takes 10 to 14 days to be received and made available at the CDC.",
        ),
        (
            "04",  # stakeholder interview notes (Kavita Rao)
            2,
            "On moving stock between C&Fs",
            "No direct IDT, only return to CDC. In practice it is two weeks, three approvals, an STO, an e-way bill each way, and the CFA that has the stock always says it needs it.",
        ),
    ],
    "block_date": [
        (
            _SOP,
            3,
            "2.3 Picking and dispatch",
            "Stock with less than 60 days to expiry is blocked and must not be picked.",
        ),
        (
            _POL,
            4,
            "7.2",
            "Stock at the CFA that falls below 60 days to expiry moves to restricted (blocked) stock in SAP and is destroyed under Section 5.6.",
        ),
    ],
    "fefo": [
        (
            _SOP,
            4,
            "Schedule 4: Service levels",
            "FEFO compliance Picks matching the WMS proposal, no unlogged overrides 100% Root cause report within 7 days",
        ),
    ],
    "min_order": [
        (
            _POL,
            5,
            "Annexure B. Scheme circular register",
            "The minimum order for every quarter-end scheme is 1.5 times the stockist's average monthly purchase of that SKU over the previous three months.",
        ),
    ],
    "cap": [
        (
            _POL,
            2,
            "4.4 Cap",
            "The value of free goods issued under all schemes in a quarter, at PTS, must not exceed 3% of the quarter's primary sales value of the portfolio.",
        ),
        (
            _POL,
            2,
            "4.3 Approval",
            "Schemes above the cap in Section 4.4 also need the CFO's approval.",
        ),
    ],
    "stockist_stock": [
        (
            _POL,
            3,
            "4.5 Stock norms for schemes",
            "A scheme must not be offered on an SKU to a stockist whose closing stock exceeds 2.5 months of average secondary for that SKU.",
        ),
        (
            _POL,
            3,
            "4.5 Stock norms for schemes",
            "Note from Commercial Finance (added in v4.0): SSS is not received for this portfolio after the DMS pilot was discontinued. Section 4.5 is confirmed by the RSM on the basis of discussion with the stockist.",
        ),
    ],
}
