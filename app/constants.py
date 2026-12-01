"""Closed sets for the Playcrate wholesale desk."""

OPEN_STAGES = ("lead", "qualified", "proposal", "negotiation")

STAGE_LABELS = {
    "lead": "Inquiry",
    "qualified": "Qualified",
    "proposal": "Quote sent",
    "negotiation": "Negotiation",
    "won": "Won",
    "lost": "Lost",
}

NEXT_STAGE = {
    "lead": "qualified",
    "qualified": "proposal",
    "proposal": "negotiation",
    "negotiation": "won",
}

CLIENT_TYPES = ("boutique", "retailer", "daycare", "online", "department")
CATEGORIES = ("plush", "wooden", "stem", "outdoor", "dolls", "vehicles", "games")
TEMPERATURES = ("hot", "warm", "cold")
SALE_STATUSES = ("pending", "packed", "shipped", "delivered", "cancelled")
AGE_RANGES = ("0-2", "3-5", "6-8", "9-12", "all")
