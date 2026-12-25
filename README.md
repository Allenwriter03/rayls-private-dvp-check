# Rayls private DvP check

Supporting files for the article **"How can two banks settle tokenized assets on-chain without revealing their balances to each other?"** by allenwriter03.

Article: https://medium.com/@allenwriter03/how-can-two-banks-settle-tokenized-assets-on-chain-without-revealing-their-balances-to-each-other-cb7c3c847adf

Both scripts are read-only. They use the Python 3 standard library only, need no wallet, and sign or send nothing. Every raw response is saved as a JSON snapshot, and its SHA-256 is printed at the end of the output file.

## Runs

| Run | Script | When (UTC) | Block | What it reads | Snapshots |
|---|---|---|---|---|---|
| 1 | `run1/verify_dvp.py` | 24 Dec 2026, 07:49 | 30,023,717 (pinned) | The three EnygmaDvp contracts on the Rayls testnet: all events, MIN/MAX_SWAP_DURATION, verified ABI | 11 |
| 2 | `run2/verify_dvp_swaps.py` | 24 Dec 2026, 08:13 | 30,026,272 (latest) | My 4 swap transactions, offer-to-settlement matching by commitB, wallet search, all RelayedPrivateSwaps events | 27 |
| 3 | `run3/verify_dvp_controls.py` | 25 Dec 2026, 18:48 | 30,253,501 (pinned) | All 10 transactions (4 swaps, 2 note splits, 2 control offers, 2 take-backs), how each offer closed, closed(commitB), MIN_DURATION, NO_DEADLINE, the relay check | 40 |

Chain: Rayls Public Chain testnet, chain ID 7295799. RPC `https://testnet-rpc.rayls.com`, explorer `https://testnet-explorer.rayls.com`.

## Check the files

```
python verify_hashes.py
```

Expected: `run1: 11/11`, `run2: 27/27`, `run3: 40/40`, `ALL MATCH`.

To rerun a script, run it in an empty folder (`python verify_dvp.py`, `python verify_dvp_swaps.py`, `python verify_dvp_controls.py`). New runs read a newer block, so counts can grow; the saved snapshots are the record used in the article.

## The swaps (23 Dec 2026, UTC)

| Swap | Offered | Settled |
|---|---|---|
| 1 USDr for 1,000 RLS | 22:11:55, [0x2c47…27bd](https://testnet-explorer.rayls.com/tx/0x2c4751ea5a28289cb16b9b44ffe52cc8f90a296ae2ebc31ca1c82cf151a127bd) | 22:19:23, [0xe482…84ad](https://testnet-explorer.rayls.com/tx/0xe4820eb103c9e3fca177e7355ea5addcaeaa73c5509d64d110d0d2f8faa784ad) |
| 0.5 USDr for 800 RLS | 22:13:34, [0x7b2f…0126](https://testnet-explorer.rayls.com/tx/0x7b2fdfed45949a97a93e658d3d9b15bca1d56b1f95c0195cd41f054a67050126) | 22:17:30, [0xe3d7…99f7](https://testnet-explorer.rayls.com/tx/0xe3d77b6d0df8fb554a1a0af2abac639ab6525594e014e9224f788d4cf62099f7) |

Amounts come from the Enygma testnet app; the chain doesn't show them. Enygma Public is a testnet pilot.

## Balance checks and controls (added 25 Dec 2026)

`controls/CONTROLS.md` reconciles both wallets' shielded balances before and after the swaps, and records two take-back controls (one offer from each wallet, taken back before acceptance), with explorer links. The app screenshots it cites are in `controls/app_screenshots/`.
