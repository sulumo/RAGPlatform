from dataclasses import dataclass, field

@dataclass
class QueryPlan:
    original: str
    queries: list[str] = field(default_factory=list)  # what gets searched