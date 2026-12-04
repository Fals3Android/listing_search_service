from typing import Literal, Self
from pydantic import BaseModel, Field, model_validator, field_validator

DEFAULT_RADIUS_MILES = 10


class ListingParameters(BaseModel):
    address: str = ''
    city: str = ''
    state: str = ''
    zip: str = ''
    q: str = ''
    status: Literal['', 'active', 'pending', 'sold'] = ''
    min_price: int | None = Field(default=None, ge=0)
    max_price: int | None = Field(default=None, ge=0)
    min_sqft: int | None = Field(default=None, ge=0)
    max_sqft: int | None = Field(default=None, ge=0)
    min_bedrooms: int | None = Field(default=None, ge=0)
    min_bathrooms: float | None = Field(default=None, ge=0)

    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
    radius_miles: float | None = Field(default=None, gt=0, le=500)

    page: int = Field(default=1, ge=1)

    @field_validator('address', 'city', 'state', 'zip', 'q', mode='before')
    @classmethod
    def strip_strings(cls, v):
        return v.strip() if isinstance(v, str) else v

    @model_validator(mode='after')
    def check_ranges(self) -> Self:
        if (self.min_price is not None and self.max_price is not None
                and self.min_price > self.max_price):
            raise ValueError('min_price cannot be greater than max_price')

        if (self.min_sqft is not None and self.max_sqft is not None
                and self.min_sqft > self.max_sqft):
            raise ValueError('min_sqft cannot be greater than max_sqft')

        if (self.lat is None) != (self.lng is None):
            raise ValueError('lat and lng must be provided together')

        if self.radius_miles is not None and self.lat is None:
            raise ValueError('radius_miles requires lat and lng')

        # default the radius when a location search has none
        if self.lat is not None and self.radius_miles is None:
            self.radius_miles = DEFAULT_RADIUS_MILES

        return self

class ListingFilters(BaseModel):
    address: str = ''
    city: str = ''
    state: str = ''
    zip: str = ''
    page: int = Field(1, ge=0)