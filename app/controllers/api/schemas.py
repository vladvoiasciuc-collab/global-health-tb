"""JSON shapes of the REST API (Pydantic DTOs), built from the service layer's types.

They are the API's public contract: renaming a field in a domain dataclass
or a column in the database must not silently change what clients receive.
Only from_domain() / from_option() change.
"""

from pydantic import BaseModel

from app.domain import Option


class CountryResponse(BaseModel):
    iso3: str
    name: str

    @classmethod
    def from_option(cls, option: Option) -> "CountryResponse":
        return cls(iso3=option.value, name=option.label)


class IndicatorResponse(BaseModel):
    code: str
    name: str

    @classmethod
    def from_option(cls, option: Option) -> "IndicatorResponse":
        return cls(code=option.value, name=option.label)
