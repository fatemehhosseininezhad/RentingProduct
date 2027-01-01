# RentingProduct

RentingProduct is a small rental marketplace for physical products. Owners list
items; renters reserve dates, pay the platform, confirm delivery, and return the
item. Successful rental completion creates an owner settlement. A delivery
failure or expired reservation creates a separate refund record for the renter.

## Architecture

The source lives under `src/rental_marketplace` and uses bounded contexts with
the direction `Presentation → Application → Domain`; Infrastructure implements
application ports. SQLAlchemy repositories persist aggregates. Gateway and file
storage implementations stay in Infrastructure. Rental, Payment, Refund, and
Payout communicate through integration events stored in a SQLAlchemy Outbox.

```text
advertisement/  identity/  rental/  payment/  refund/  payout/  shared/
presentation/api/                 composition_root.py  config/
```

## Install and run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
uvicorn rental_marketplace.presentation.api.main:app --app-dir src --reload
```

Open `http://127.0.0.1:8000/docs` for Swagger. Startup initializes missing
tables. `DATABASE_URL` defaults to `sqlite:///./renting_product.db`. The project
uses SQLAlchemy `create_all`, not schema migrations; an existing development
database with an older schema must be backed up and recreated before using new
Payment, Refund, or Outbox columns/tables.

Run tests:

```bash
python -m pytest -q
```

## Environment

Copy `.env.example`. Defaults use local SQLite, local advertisement image files,
FakeGateway, and development-only demo routes. Set `APP_ENVIRONMENT=production`
to omit every `/api/v1/demo` route. Set `JWT_SECRET_KEY` to a private random
value of at least 32 characters outside local development.

| Variable | Purpose | Default |
| --- | --- | --- |
| `DATABASE_URL` | SQLAlchemy database URL | `sqlite:///./renting_product.db` |
| `APP_ENVIRONMENT` | Enables demo routes for `development` or `demo` | `development` |
| `PAYMENT_GATEWAY` | `fake` or `zarinpal` | `fake` |
| `PAYMENT_CALLBACK_URL` | Public callback URL configured with provider | localhost URL |
| `PAYMENT_TIMEOUT` | Provider HTTP timeout in seconds | `10` |
| `ZARINPAL_MERCHANT_ID` | Zarinpal merchant ID | unset |
| `ZARINPAL_SANDBOX` | Select Zarinpal sandbox endpoints | `true` |
| `JWT_SECRET_KEY` | JWT signing key | process-local development key |
| `ADVERTISEMENT_IMAGE_STORAGE_PATH` | Local image directory | `./advertisement_images` |

Never put real merchant credentials or production JWT keys in Git.

## Payment and gateway behavior

`PaymentGateway` defines payment request, verification, payment status, and
request-status operations. Payment amount comes from Rental's persisted price
snapshot. The callback's `Status` is not proof: callback handling looks up the
stored authority and calls server-side gateway verification with the stored
amount. Payment verification and `PaymentSucceeded` outbox insertion commit
together. The Outbox processor confirms the Rental only after that event is
handled. Duplicate callbacks do not publish another success event.

Payment states are `PENDING`, `PROCESSING`, `SUCCEEDED`, `FAILED`, and `UNKNOWN`.
Unknown means gateway outcome is unclear; it blocks duplicate payment initiation
and does not confirm or release the Rental. The manual reconciliation operation
asks the configured gateway for status when supported.

`FakeGateway` makes no network calls. Each payment request uses the Payment ID
as its stable idempotency key, and tests/demo code can select success, failure,
unknown, wrong amount, or timeout. A timed-out fake request retains its simulated
authority so reconciliation can recover it.

`ZarinpalGateway` uses the v4 request and verify endpoints, takes merchant ID
from environment settings, and selects sandbox or production URLs. Provider
callback query values are never treated as proof. Zarinpal has no project-level
lookup by our idempotency key in this adapter, so a timeout before receiving an
authority stays `UNKNOWN` for manual reconciliation. No live credentials were
available, so no real provider payment was run. See the
[ZarinPal-Lab project](https://github.com/ZarinPal-Lab) and its
[v4 request example](https://github.com/ZarinPal-Lab/Zarinpal-RestAPI-Sample-php/blob/master/Request.php).

## Refunds and payouts

Refund is a distinct record linked to the original successful Payment. Current
business flow creates one full-amount refund per payment, with database
uniqueness preventing duplicates. `FakeRefundGateway` supports success,
failure, and ambiguous timeout with later status reconciliation. There is no
Zarinpal refund adapter in this project; with Zarinpal selected, refunds remain
pending and require a provider-approved refund integration or a separately
recorded manual refund process. A bank transfer is not treated as a refund.

Payout is an outbound owner settlement, created only after `RentalCompleted`
(return confirmed). Payout ID is also the bank-transfer idempotency key.
`FakeBankTransfer` supports success, failure, and timeout; reconciliation checks
the stored fake result instead of blindly sending a second transfer. There is
no real bank-transfer provider configured.

## University demonstration

1. Start the API with the default FakeGateway and open `/docs`.
2. Register one owner and one renter with different valid phone, national code,
   and IBAN values. Log in as owner and use **Authorize** with the bearer token.
3. Create an advertisement. Log in as renter, request that advertisement for a
   non-overlapping date range, then call `POST /api/v1/payments` with its rental
   ID. Response contains fake `redirect_url` and gateway authority.
4. Call `POST /api/v1/demo/payments/{payment_id}/simulate` with
   `{"outcome":"success"}` as renter. Server-side FakeGateway verification
   succeeds and Rental becomes `CONFIRMED` automatically.
5. As renter, confirm receipt, request return. As owner, confirm return. Rental
   becomes `COMPLETED` and one owner settlement appears in `GET /api/v1/payouts/me`.
   As owner call `POST /api/v1/demo/payouts/{payout_id}/process` with
   `{"outcome":"success"}`.
6. For refund demo, create another rental/payment and simulate payment success.
   Mark delivery failed as renter. Outbox creates a refund visible through
   `GET /api/v1/refunds/me`; call
   `POST /api/v1/demo/refunds/{refund_id}/process` with
   `{"outcome":"success"}`.
7. Repeat steps with `failure` to see payment rejection, or use `timeout` in
   payment/refund/payout simulation. Inspect resulting `UNKNOWN` state, then
   call `POST /api/v1/demo/reconcile` to resolve known fake results.

The development endpoints require normal bearer authentication except the
manual reconciliation endpoint. They are not registered when
`APP_ENVIRONMENT=production`.

## Zarinpal Sandbox setup

1. Obtain a sandbox-capable merchant ID through Zarinpal.
2. Set `PAYMENT_GATEWAY=zarinpal`, `ZARINPAL_MERCHANT_ID`, and
   `ZARINPAL_SANDBOX=true` in local `.env`.
3. Set `PAYMENT_CALLBACK_URL` to an HTTPS URL reachable by Zarinpal. Localhost
   is suitable only for fake demos unless exposed through an approved tunnel.
4. Initiate a payment and allow the provider to return to
   `/api/v1/payments/callback?Authority=...&Status=...`. Server verifies using
   the amount stored for that Payment.

Sandbox merchant permissions and current provider behavior require validation
with the actual merchant account. Automatic refunds and owner bank transfers
remain unavailable without corresponding provider adapters and credentials.
