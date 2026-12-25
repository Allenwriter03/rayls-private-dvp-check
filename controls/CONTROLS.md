# Balance checks and take-back controls

Source: screenshots of the Enygma testnet app (`app_screenshots/`). The transactions are captured and hashed in run 3 (`run3/`, pinned to block 30,253,501, 25 Dec 2026 18:48 UTC), which also confirms each control offer closed with a Reclaimed event and no Settled event. Times in UTC (the app shows UTC+1). Enygma Public is a testnet pilot. "Shielded" balances are visible to the account and the auditor only.

## 1. Both legs of the two swaps (23 Dec 2026)

| @wallet_101 (0x7d1c…AD69), shielded | RLS | USDr |
|---|---|---|
| Before (screenshot 01) | 2,076.6827 | 7 |
| Split fee, 22:11:06, [0xe40a8823…05bfa009](https://testnet-explorer.rayls.com/tx/0xe40a8823950463f9fda9ab0d8d2531d8bf55289802744be6f8d87ee105bfa009) | −154.56 | |
| Two offer fees, 126.96 each | −253.92 | |
| Swaps: received from / given to @z | +1,800 | −1.5 |
| After (screenshot 02) | **3,468.2027** | **5.5** |

| @z (0xb1a5…8D79), shielded | RLS | USDr |
|---|---|---|
| Before (screenshot 03) | 5,265.19 | 5 |
| Swaps: given to / received from @wallet_101 | −1,800 | +1.5 |
| Two settlement fees, 154.56 each (screenshot 15) | −309.12 | |
| After the swaps (calculated; confirmed by the exact later states below) | 3,156.07 | 6.5 |

Public balances of both wallets did not change.

## 2. Take-back controls (an offer that is not accepted)

**@wallet_101 offers 1 RLS for 100 USDr to @z, then takes it back (24 Dec 2026)**

| Step | Shielded RLS | Under offer | Transaction |
|---|---|---|---|
| Start | 3,468.2027 | 0 | |
| Split, −82.8 RLS fee, 22:18:39 | | | [0x5c778680…cae38675](https://testnet-explorer.rayls.com/tx/0x5c778680e9d53f2f8c0a88de9fd88f8b68f4fcd2511d66b78c95dea2cae38675) |
| Offer, −126.96 RLS fee, 22:19:44 (screenshot 08) | 3,257.4427 | 1 RLS | [0xfb254f29…4e8acf25](https://testnet-explorer.rayls.com/tx/0xfb254f29e01429ce87fb82b0b0b0b3ff00339ad455f6aa1d5f177d994e8acf25) |
| Take-back, +1 RLS, −110.40 RLS fee, 22:25:43 (screenshot 10) | 3,148.0427 | 0 | [0x1d8b53ec…2fe55a69](https://testnet-explorer.rayls.com/tx/0x1d8b53ecb611ef68cb01706c7d8e13491ff2747bd11d7216bb801d542fe55a69) |

USDr stayed at 5.5 throughout.

**@z offers 1 USDr for 100 RLS to @wallet_101, then takes it back (25 Dec 2026)**

| Step | Shielded RLS | Shielded USDr | Under offer | Transaction |
|---|---|---|---|---|
| Start (calculated) | 3,156.07 | 6.5 | 0 | |
| Offer, −126.96 RLS fee, 00:57:14 (screenshot 12) | 3,029.11 | 5.5 | 1 USDr | [0x3ba6cea2…ac30d0c8](https://testnet-explorer.rayls.com/tx/0x3ba6cea25387ba8767dfc35a6d306448ebc479cfb0539b14cb0a41f4ac30d0c8) |
| Take-back, +1 USDr, −110.40 RLS fee, 01:05:28 (screenshot 14) | 2,918.71 | 6.5 | 0 | [0x51cfc265…6dadd1ef](https://testnet-explorer.rayls.com/tx/0x51cfc2651cfe1d7548b767597db097c5e4d837ed916f6dc74e21e9b46dadd1ef) |

## 3. Fees seen (RLS, from the app and the FeeSettled events)

| Action | Total | Relayer gas | Rayls Foundation (15%) |
|---|---|---|---|
| Offer | 126.96 | 110.40 | 16.56 |
| Settlement | 154.56 | 134.40 | 20.16 |
| Take-back | 110.40 | 96.00 | 14.40 |
| Note split | varies (154.56 and 82.8 seen) | | |

## What this shows and doesn't

- Shows: both legs moved in each swap (balances of both wallets); the counterparty's app showed the decrypted terms (screenshots 04, 15); an offer that is taken back returns the asset and settles nothing, in both directions.
- Doesn't show: a forced failure partway through a swap, or what the counterparty can decrypt at the cryptographic level (the app's view is reported as shown).
