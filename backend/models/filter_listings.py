from pydantic import BaseModel, Field


class FilterListings(BaseModel):
    address: str = ''
    min_price: int | None = Field(default=None, ge=0)
    max_price: int | None = Field(default=None, ge=0)
    min_sqft: int | None = Field(default=None, ge=0)
    max_sqft: int | None = Field(default=None, ge=0)
    min_bedrooms: int | None = Field(default=None, ge=0)
    min_bathrooms: float | None = Field(default=None, ge=0)
    city: str = ''
    state: str = ''
    zip: str = ''
    page: int = Field(1, ge=0)
    q: str = ''
    status: str = ''