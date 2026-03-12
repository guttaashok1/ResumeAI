from pydantic import BaseModel


class CheckoutRequest(BaseModel):
    tier: str  # "pro" or "career_plus"


class CheckoutResponse(BaseModel):
    checkout_url: str


class PortalResponse(BaseModel):
    portal_url: str
