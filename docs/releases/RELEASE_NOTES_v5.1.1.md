# SpeedyBot 5.1.1

Released: 2026-12-12

## Fixed

- 3x-ui can reply with HTTP 200 and `{"success":false,"msg":"Obtain (record not found)","obj":null}` when SpeedyBot checks whether a client exists before creating it. SpeedyBot now recognizes that specific wrapped message as a missing client. New purchases and trials can proceed to client creation instead of being marked failed.
- Unrelated panel errors such as a locked database or failed API authentication continue to raise an error and are sent to administrators with context. Customers continue to receive a generic error message.

## Update and verify

Run `bash update.sh` as root from `/root/SpeedyBot`. The updater validates the code, stages dependencies, backs up the app and database, then restarts the bot with rollback available if startup fails.

After the update:

1. Issue a free trial to a test Telegram account that does not already have a panel client.
2. Make a low-cost test purchase and confirm payment/order processing creates one client in the intended inbound.
3. Open the resulting subscription link from a network outside the VPS. Confirm it returns HTTP 200 and imports in Hiddify or v2rayNG.
4. If importing still returns 404, record the test time, client app, and whether both `sub.speed-ping.com` and the fallback host fail. Do not change the `/sub/` path until existing subscription links are accounted for.

The subscription endpoint was returning valid subscription content during the incident investigation. This release does not alter panel hosts, ports, TLS settings, or existing subscription URLs.
