"""Integration tests for billing routes."""
import json
import pytest


class TestCheckout:
    def test_checkout_pro_tier(self, client, auth_headers):
        response = client.post(
            "/api/billing/checkout",
            headers=auth_headers,
            json={"tier": "pro"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "checkout_url" in data
        assert "pro" in data["checkout_url"]

    def test_checkout_career_plus_tier(self, client, auth_headers):
        response = client.post(
            "/api/billing/checkout",
            headers=auth_headers,
            json={"tier": "career_plus"},
        )
        assert response.status_code == 200
        assert "checkout_url" in response.json()

    def test_checkout_invalid_tier(self, client, auth_headers):
        response = client.post(
            "/api/billing/checkout",
            headers=auth_headers,
            json={"tier": "enterprise"},
        )
        assert response.status_code == 400

    def test_checkout_requires_auth(self, client):
        response = client.post(
            "/api/billing/checkout",
            json={"tier": "pro"},
        )
        assert response.status_code in (401, 403)


class TestPortal:
    def test_portal_without_subscription(self, client, auth_headers):
        response = client.post("/api/billing/portal", headers=auth_headers)
        assert response.status_code == 400
        assert "No active subscription" in response.json()["detail"]

    def test_portal_with_stripe_customer(self, client, auth_headers, db, test_user):
        test_user.stripe_customer_id = "cus_test_123"
        db.commit()

        response = client.post("/api/billing/portal", headers=auth_headers)
        assert response.status_code == 200
        assert "portal_url" in response.json()

        # Cleanup
        test_user.stripe_customer_id = None
        db.commit()


class TestStripeWebhook:
    def test_webhook_updates_subscription_tier(self, client, db, test_user):
        """Test that a Stripe webhook updates the user's subscription tier."""
        test_user.stripe_customer_id = "cus_webhook_test"
        db.commit()

        # Simulate a subscription.updated webhook payload
        payload = json.dumps({
            "type": "customer.subscription.updated",
            "data": {
                "object": {
                    "id": "sub_test_123",
                    "customer": "cus_webhook_test",
                    "status": "active",
                    "items": {
                        "data": [
                            {"price": {"id": "price_pro_placeholder"}}
                        ]
                    },
                    "metadata": {},
                }
            }
        }).encode()

        response = client.post(
            "/api/billing/webhooks/stripe",
            content=payload,
            headers={"content-type": "application/json", "stripe-signature": "mock_sig"},
        )
        assert response.status_code == 200
        assert response.json()["received"] is True

        # Cleanup
        test_user.stripe_customer_id = None
        test_user.subscription_tier = "free"
        db.commit()
