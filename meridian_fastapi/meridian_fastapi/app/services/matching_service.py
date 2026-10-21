from typing import Literal, TypedDict


Availability = Literal["Available", "Limited", "Unavailable"]


class SyntheticProvider(TypedDict):
    provider_id: str
    provider_name: str
    specialty: str
    location: str
    availability: Availability
    capacity: int


class ProviderMatch(TypedDict):
    provider_id: str
    provider_name: str
    specialty: str
    location: str
    availability: Availability
    match_score: float


# Synthetic records for development only; capacity is the number of open slots.
SYNTHETIC_PROVIDERS: tuple[SyntheticProvider, ...] = (
    {
        "provider_id": "SYN-P-001",
        "provider_name": "Synthetic Provider 001",
        "specialty": "Cardiology",
        "location": "Hyderabad",
        "availability": "Available",
        "capacity": 8,
    },
    {
        "provider_id": "SYN-P-002",
        "provider_name": "Synthetic Provider 002",
        "specialty": "Cardiology",
        "location": "Hyderabad",
        "availability": "Limited",
        "capacity": 4,
    },
    {
        "provider_id": "SYN-P-003",
        "provider_name": "Synthetic Provider 003",
        "specialty": "Cardiology",
        "location": "Bengaluru",
        "availability": "Available",
        "capacity": 9,
    },
    {
        "provider_id": "SYN-P-004",
        "provider_name": "Synthetic Provider 004",
        "specialty": "Cardiology",
        "location": "Chennai",
        "availability": "Unavailable",
        "capacity": 0,
    },
    {
        "provider_id": "SYN-P-005",
        "provider_name": "Synthetic Provider 005",
        "specialty": "Neurology",
        "location": "Hyderabad",
        "availability": "Available",
        "capacity": 6,
    },
    {
        "provider_id": "SYN-P-006",
        "provider_name": "Synthetic Provider 006",
        "specialty": "Neurology",
        "location": "Pune",
        "availability": "Limited",
        "capacity": 3,
    },
    {
        "provider_id": "SYN-P-007",
        "provider_name": "Synthetic Provider 007",
        "specialty": "Orthopedics",
        "location": "Hyderabad",
        "availability": "Limited",
        "capacity": 5,
    },
    {
        "provider_id": "SYN-P-008",
        "provider_name": "Synthetic Provider 008",
        "specialty": "Dermatology",
        "location": "Bengaluru",
        "availability": "Available",
        "capacity": 7,
    },
    {
        "provider_id": "SYN-P-009",
        "provider_name": "Synthetic Provider 009",
        "specialty": "General Medicine",
        "location": "Chennai",
        "availability": "Available",
        "capacity": 10,
    },
)

SPECIALTY_WEIGHT = 40.0
LOCATION_WEIGHT = 30.0
AVAILABILITY_WEIGHT = 20.0
CAPACITY_WEIGHT = 10.0

_AVAILABILITY_SCORES: dict[str, dict[Availability, float]] = {
    "urgent": {"Available": 20.0, "Limited": 5.0, "Unavailable": 0.0},
    "routine": {"Available": 20.0, "Limited": 12.0, "Unavailable": 0.0},
}


def match_providers(
    required_specialty: str,
    referral_location: str,
    urgency: str,
) -> list[ProviderMatch]:
    """Rank synthetic providers using a transparent, 100-point weighted score.

    Specialty must match exactly (case-insensitively) to be considered. Scores
    then sum: specialty 40, exact location 30, availability up to 20, and
    remaining capacity up to 10 points. High and Emergency referrals prioritize
    Available providers over Limited providers more strongly.
    """
    specialty_key = required_specialty.strip().casefold()
    location_key = referral_location.strip().casefold()
    availability_scores = _AVAILABILITY_SCORES[
        "urgent" if urgency.casefold() in {"high", "emergency"} else "routine"
    ]

    scored: list[tuple[float, SyntheticProvider]] = []
    for provider in SYNTHETIC_PROVIDERS:
        if provider["specialty"].casefold() != specialty_key:
            continue

        specialty_score = SPECIALTY_WEIGHT
        location_score = (
            LOCATION_WEIGHT
            if provider["location"].casefold() == location_key
            else 0.0
        )
        availability_score = availability_scores[provider["availability"]]
        capacity_score = min(max(provider["capacity"], 0), 10) / 10 * CAPACITY_WEIGHT
        total_score = min(
            specialty_score + location_score + availability_score + capacity_score,
            SPECIALTY_WEIGHT + LOCATION_WEIGHT + AVAILABILITY_WEIGHT + CAPACITY_WEIGHT,
        )
        scored.append((round(total_score, 1), provider))

    scored.sort(key=lambda item: (-item[0], item[1]["provider_id"]))
    return [
        {
            "provider_id": provider["provider_id"],
            "provider_name": provider["provider_name"],
            "specialty": provider["specialty"],
            "location": provider["location"],
            "availability": provider["availability"],
            "match_score": score,
        }
        for score, provider in scored
    ]
