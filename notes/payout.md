---
status: live
source: claude-code
stale_when: !cmd git grep -q "CUSTODY_RETIRED"
---

# Vendor payout

Custody is retired. No new funds enter the escrow. <!-- record: hand=oscar; when=2026-08-09; checked=holds; via=favour.md -->

Payouts settle as a plain transfer from the relayer wallet. <!-- record: hand=claude-code; when=2026-08-09; checked=never -->

The escrow contract holds user funds on-chain. <!-- record: hand=claude-code; when=2026-07-17; checked=never -->

Do not open self-funding until the owner key moves off the hot wallet. <!-- record: hand=oscar; when=2026-07-17; checked=holds; via=typed -->
