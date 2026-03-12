import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.routers.deps import get_current_user
from app.schemas.billing import CheckoutRequest, CheckoutResponse, PortalResponse
from app.services import stripe_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/billing", tags=["billing"])


@router.post("/checkout", response_model=CheckoutResponse)
def create_checkout(
    req: CheckoutRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if req.tier not in ("pro", "career_plus"):
        raise HTTPException(status_code=400, detail="Invalid tier. Use 'pro' or 'career_plus'.")

    url = stripe_service.create_checkout_session(
        user_id=current_user.id,
        user_email=current_user.email,
        tier=req.tier,
        stripe_customer_id=current_user.stripe_customer_id,
    )
    return CheckoutResponse(checkout_url=url)


@router.post("/portal", response_model=PortalResponse)
def create_portal(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not current_user.stripe_customer_id:
        raise HTTPException(status_code=400, detail="No active subscription found")

    url = stripe_service.create_portal_session(current_user.stripe_customer_id)
    return PortalResponse(portal_url=url)


@router.post("/webhooks/stripe", status_code=status.HTTP_200_OK)
async def stripe_webhook(request: Request, db: Session = Depends(get_db)):
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature", "")

    event = stripe_service.handle_webhook(payload, sig_header)
    if event is None:
        raise HTTPException(status_code=400, detail="Invalid webhook signature")

    event_type = event.get("type", "")
    logger.info(f"Stripe webhook received: {event_type}")

    if event_type in ("customer.subscription.updated", "customer.subscription.created"):
        _handle_subscription_update(event["data"]["object"], db)
    elif event_type == "customer.subscription.deleted":
        _handle_subscription_deleted(event["data"]["object"], db)

    return {"received": True}


def _handle_subscription_update(subscription: dict, db: Session):
    customer_id = subscription.get("customer")
    if not customer_id:
        return

    user = db.query(User).filter(User.stripe_customer_id == customer_id).first()
    if not user:
        # First time: store customer ID and subscription
        # (user_id is in metadata from checkout)
        metadata = subscription.get("metadata", {})
        user_id = metadata.get("user_id")
        if user_id:
            user = db.query(User).filter(User.id == user_id).first()
            if user:
                user.stripe_customer_id = customer_id

    if not user:
        return

    items = subscription.get("items", {}).get("data", [])
    price_id = items[0]["price"]["id"] if items else ""
    user.subscription_tier = stripe_service.get_tier_from_price_id(price_id)
    user.subscription_status = subscription.get("status", "active")
    user.stripe_subscription_id = subscription.get("id")
    db.commit()


def _handle_subscription_deleted(subscription: dict, db: Session):
    customer_id = subscription.get("customer")
    if not customer_id:
        return

    user = db.query(User).filter(User.stripe_customer_id == customer_id).first()
    if user:
        user.subscription_tier = "free"
        user.subscription_status = "cancelled"
        user.stripe_subscription_id = None
        db.commit()
