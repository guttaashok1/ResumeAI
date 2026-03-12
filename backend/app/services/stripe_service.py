"""
Stripe billing service — mock mode returns local URLs.
Set USE_MOCK_STRIPE=false and provide STRIPE_SECRET_KEY for real billing.
"""
import logging

from app.config import settings

logger = logging.getLogger(__name__)

TIER_LIMITS = {
    "free": 3,
    "pro": 999999,
    "career_plus": 999999,
}


def create_checkout_session(
    user_id: str,
    user_email: str,
    tier: str,
    stripe_customer_id: str | None = None,
) -> str:
    """Create a Stripe Checkout session and return the URL."""
    if settings.use_mock_stripe:
        mock_url = f"{settings.frontend_url}/mock-checkout?tier={tier}&user_id={user_id}"
        logger.info(f"[MOCK STRIPE] Checkout URL for {user_email} tier={tier}: {mock_url}")
        return mock_url

    import stripe
    stripe.api_key = settings.stripe_secret_key

    price_id = (
        settings.stripe_price_pro
        if tier == "pro"
        else settings.stripe_price_career_plus
    )

    params = {
        "payment_method_types": ["card"],
        "line_items": [{"price": price_id, "quantity": 1}],
        "mode": "subscription",
        "success_url": f"{settings.frontend_url}/dashboard?upgrade=success",
        "cancel_url": f"{settings.frontend_url}/pricing",
        "client_reference_id": user_id,
        "customer_email": user_email if not stripe_customer_id else None,
        "customer": stripe_customer_id,
        "metadata": {"user_id": user_id, "tier": tier},
    }
    # Remove None values
    params = {k: v for k, v in params.items() if v is not None}

    session = stripe.checkout.Session.create(**params)
    return session.url


def create_portal_session(stripe_customer_id: str) -> str:
    """Create a Stripe Customer Portal session URL."""
    if settings.use_mock_stripe:
        mock_url = f"{settings.frontend_url}/mock-portal?customer={stripe_customer_id}"
        logger.info(f"[MOCK STRIPE] Portal URL for customer {stripe_customer_id}: {mock_url}")
        return mock_url

    import stripe
    stripe.api_key = settings.stripe_secret_key

    session = stripe.billing_portal.Session.create(
        customer=stripe_customer_id,
        return_url=f"{settings.frontend_url}/dashboard",
    )
    return session.url


def handle_webhook(payload: bytes, sig_header: str) -> dict | None:
    """Verify and parse a Stripe webhook event."""
    if settings.use_mock_stripe:
        import json
        try:
            return json.loads(payload)
        except Exception:
            return None

    import stripe
    stripe.api_key = settings.stripe_secret_key

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.stripe_webhook_secret
        )
        return event
    except stripe.error.SignatureVerificationError as e:
        logger.warning(f"Stripe webhook signature invalid: {e}")
        return None


def get_tier_from_price_id(price_id: str) -> str:
    """Map Stripe price ID to subscription tier."""
    if price_id == settings.stripe_price_pro:
        return "pro"
    elif price_id == settings.stripe_price_career_plus:
        return "career_plus"
    return "free"


def can_optimize(current_count: int, tier: str) -> bool:
    """Check if user has remaining optimizations for their tier."""
    return current_count < TIER_LIMITS.get(tier, 3)
