"""
models.py — Member and Household dataclasses
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Member:
    member_id: str
    first_name: str
    last_name: str
    role: str                    # Head | Spouse | Adult | Child
    cell: str = ""
    email: str = ""
    birthdate: str = ""
    is_child: bool = False
    gender: str = ""             # "M" | "F" | "" — men list first in a household
    # Serving on the elders & staff page. Separate from `role`, which is the
    # member's position within their household and drives card ordering.
    # One person can serve in both groups, e.g. a pastor who is also an elder.
    serving_groups: List[str] = field(default_factory=list)   # subset of ["elder", "staff"]
    serving_title: str = ""      # staff title; defaults to the group label
    serving_order: int = 0       # optional manual ordering within a group
    show_photo: bool = True
    active: bool = True
    include_in_directory: bool = True

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()

    @property
    def initials(self) -> str:
        parts = [self.first_name[:1], self.last_name[:1]]
        return "".join(p for p in parts if p).upper()

    def serving_label(self, group: str) -> str:
        """
        Title shown under this person in one section of the elders & staff page.

        serving_title describes the staff job, so someone who is both staff and
        elder reads simply "Elder" in the Elders section and carries their title
        under Staff. Someone who is only an elder can still have a custom title.
        """
        if group == "elder" and "staff" in self.serving_groups:
            return "Elder"
        return self.serving_title or group.title()

    @property
    def sort_order(self) -> tuple:
        """Order of adults in a household: men first (house style for names
        like "John & Jane Smith"), then by role, then spreadsheet order (the
        sort is stable). Drives the household label, headshots and contacts."""
        order = {"Head": 0, "Spouse": 1, "Adult": 2, "Child": 3}
        return (0 if self.gender == "M" else 1, order.get(self.role, 2))


@dataclass
class Household:
    household_id: str
    address: str = ""
    city: str = ""
    state: str = ""
    zip_code: str = ""
    # True when the household opted out of showing its address. The address
    # fields are blanked at parse time, so this only controls how the gap reads.
    address_hidden: bool = False
    zone: str = ""               # filled in by geo clustering
    members: List[Member] = field(default_factory=list)

    @property
    def adults(self) -> List[Member]:
        return sorted(
            [m for m in self.members if not m.is_child],
            key=lambda m: m.sort_order
        )

    @property
    def children(self) -> List[Member]:
        return [m for m in self.members if m.is_child]

    @property
    def head(self) -> Optional[Member]:
        for m in self.members:
            if m.role == "Head":
                return m
        # Otherwise the first adult in display order, so the household sorts
        # under the same name its label starts with.
        if self.adults:
            return self.adults[0]
        return self.members[0] if self.members else None

    @property
    def last_name(self) -> str:
        h = self.head
        return h.last_name if h else ""

    @property
    def display_name(self) -> str:
        """e.g. 'John & Jane Smith' or 'John Smith' or 'John Smith & Jane Doe'."""
        adults = self.adults
        if not adults:
            return "Empty Household"
        
        if len(adults) == 1:
            return adults[0].full_name
        
        # Two or more adults
        main_adults = adults[:2]
        if main_adults[0].last_name == main_adults[1].last_name:
            # Same last name: "John & Jane Smith"
            return f"{main_adults[0].first_name} & {main_adults[1].first_name} {main_adults[0].last_name}"
        else:
            # Different last names: "John Smith & Jane Doe"
            return f"{main_adults[0].full_name} & {main_adults[1].full_name}"

    @property
    def city_state(self) -> str:
        parts = [self.city, self.state, self.zip_code]
        return ", ".join(p for p in [self.city, self.state] if p) + (
            f" {self.zip_code}" if self.zip_code else ""
        )

    @property
    def sort_key(self) -> str:
        return self.last_name.lower()
