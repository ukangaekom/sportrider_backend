from pydantic import BaseModel, Field


class PaymentInitiateRequest(BaseModel):
    order_id: int


class PaymentInitiateResponse(BaseModel):
    order_id: int
    payment_reference: str
    checkout_url: str
    amount: float
    status: str


class OPayWebhookPayload(BaseModel):
    reference: str
    order_id: int
    driver_id: int
    amount: float
    status: str  # SUCCESS, FAILED
    signature: str
