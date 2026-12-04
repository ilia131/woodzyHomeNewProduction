# Payment integrations

Zibal is the primary gateway. Verify the official request, verify and inquiry contracts against https://help.zibal.ir/ before activation. Convert the order amount from tomans to rials at the adapter boundary. Persist tracking identifiers and verify the provider's final amount before fulfilling an order. Ambiguous gateway responses require reconciliation.

Torob Pay, Digipay, Tara and SnappPay require official merchant contracts and onboarding. Each has a separate adapter boundary and remains disabled until its documented lifecycle is implemented and validated.

## Implemented Zibal operations

The request, hosted checkout URL and verification contracts are based on the [official Zibal SDK](https://github.com/zibalco/gateway-nodejs) and [official Zibal plugin](https://github.com/zibalco/wordpress-zibal-ClassiPress). The documentation portal was unreachable from Cloud. A response must carry a verified paid status and an exact amount in rials before inventory is deducted and the order moves to paid. Missing proof, duplicate verification without amount evidence and timeouts leave a tracked payment open for reconciliation. Call python manage.py reconcile_zibal TRACK_ID to retry verification. Direct inquiry, gateway cancellation and refunds require their merchant-specific documented contracts.

Create the zibal provider in Django Admin, set it active, set ZIBAL_ENABLED=1, and supply the merchant ID and full HTTPS callback URL ending in /api/v1/payments/zibal/callback/. Keep the merchant credential in the process environment. No merchant transactions were executed in automated tests.

## Credit merchant onboarding

- Torob Pay needs its merchant payment contract and credentials. The public [Torob Shop API](https://github.com/Torob/Torob-Sync) describes shop and product operations and was not used for payment initiation.
- Digipay needs account-scoped credit/UPG onboarding credentials and an approved sandbox. [Merchant developer documentation](https://www.mydigipay.com/developers/docs/upg/)
- Tara and SnappPay need approved merchant documentation, credentials and verification environments.

All four adapter classes advertise no capabilities until their real merchant workflows are installed. No credit provider calls were made.

An exact zero balance skips the gateway and enters fulfillment without a payment transaction. For a paid order, the gateway path requires intact stock reservations and an amount consistent with the immutable order-line snapshots. Secure merchant credentials are provisioned via environment variables. Callback parameters never constitute payment evidence.
