from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class NewDocument:
    title: str
    file_name: str
    content_hash: str