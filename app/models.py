from pydantic import BaseModel


class NationalityCount(BaseModel):
    nationality: str
    country_code: str
    artist_count: int
    artists: list[str]


class NationalitySummary(BaseModel):
    total_unique_nationalities: int
    total_unique_artists: int
    nationalities: list[NationalityCount]
    unresolved_artists: list[str]
