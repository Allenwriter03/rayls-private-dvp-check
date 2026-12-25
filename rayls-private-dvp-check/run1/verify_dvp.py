"""
How can two banks settle tokenized assets on-chain without revealing their balances to each other?
RUN 1: read-only check of the EnygmaDvp contracts on the Rayls Public Chain testnet (chain ID 7295799).
No wallet, nothing signed or sent.

  A. For each of the three verified EnygmaDvp contracts the explorer lists, count its transactions and
     every event it has emitted, by event name (SwapInitiated, Settled, SwapTimedOut, Payment, CoinLocked...).
  B. For the live one (the contract both Enygma vaults point to), read its swap settings at one pinned block:
     MIN_SWAP_DURATION and MAX_SWAP_DURATION.
  C. From the live contract's verified ABI on the explorer: the fields each swap-related event would publish
     (SwapInitiated, Settled, SwapTimedOut, CoinLocked, CoinUnlocked, Payment), flagging any address or amount field.
  D. If any swap events exist, print the newest 3 with their fields.

Every raw response is saved to ./snapshot_dvp/ and its SHA-256 printed at the end.
Run in an EMPTY folder, once:   python verify_dvp.py
Writes output_dvp.txt itself. Python 3, standard library only.
"""
import json, os, re, time, hashlib, urllib.request, datetime as dt
from collections import Counter

RPC = "https://testnet-rpc.rayls.com"
API = "https://testnet-explorer.rayls.com/api/v2"
DVPS = {"EnygmaDvp (live, used by the vaults)": "0x7eC57A8F97B636a4B54633df826b2A4311018996",
        "EnygmaDvp (second deployment)": "0xF8B11Cdf9bC48F3308baf2CA8B2e812b8F5c8fD6",
        "EnygmaDvp (third deployment)": "0xF99d0E8b74cf0cAFa47d0Bb37FC4d25C3773BE19"}
LIVE = "0x7eC57A8F97B636a4B54633df826b2A4311018996"
SWAP_EVENTS = ("SwapInitiated", "Settled", "SwapTimedOut")

os.makedirs("snapshot_dvp", exist_ok=True)
OUT = open("output_dvp.txt", "w", encoding="utf-8")
_p = print
def print(*a):
    s = " ".join(str(x) for x in a); _p(s); OUT.write(s + "\n"); OUT.flush()
SAVED, N = [], [0]
def fetch(name, url, body=None):
    out, last = None, None
    for i in range(4):
        try:
            hdr = {"User-Agent": "dvp-check", "Accept": "application/json"}
            if body: hdr["Content-Type"] = "application/json"
            out = json.load(urllib.request.urlopen(urllib.request.Request(url, body, hdr), timeout=60)); break
        except Exception as e:
            last = e; time.sleep(2 * (i + 1))
    N[0] += 1
    p = f"snapshot_dvp/{N[0]:03d}_{re.sub(r'[^A-Za-z0-9_.-]', '_', name)}.json"
    json.dump({"url": url, "body": body.decode() if body else None, "response": out,
               "error": None if out is not None else str(last)}, open(p, "w"), indent=1)
    SAVED.append(p)
    return out
def rpc(method, params):
    r = fetch(f"rpc_{method}", RPC, json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode())
    return (r or {}).get("result")

print("EnygmaDvp check on the Rayls Public Chain testnet")
print(f"run at {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M} UTC")
cid = rpc("eth_chainId", [])
blk = rpc("eth_getBlockByNumber", ["latest", False])
PIN = blk["number"]
print(f"   chain ID {int(cid, 16)} ({'matches' if int(cid, 16) == 7295799 else 'DOES NOT MATCH'} 7295799), pinned to block "
      f"{int(PIN, 16):,} ({dt.datetime.fromtimestamp(int(blk['timestamp'], 16), dt.timezone.utc):%Y-%m-%d %H:%M:%S} UTC)")
print()

swap_logs = []
print("A. ACTIVITY OF EACH EnygmaDvp CONTRACT (all time, from the explorer)")
for label, a in DVPS.items():
    c = fetch(f"counters_{a[:8]}", f"{API}/addresses/{a}/counters") or {}
    logs, params, page = [], "", 0
    while True:
        page += 1
        d = fetch(f"logs_{a[:8]}_p{page:02d}", f"{API}/addresses/{a}/logs{params}")
        if not d: break
        logs += d.get("items", [])
        nxt = d.get("next_page_params")
        if not nxt or page >= 80: break
        params = "?" + "&".join(f"{k}={v}" for k, v in nxt.items())
        time.sleep(0.3)
    names = Counter(((l.get("decoded") or {}).get("method_call") or "undecoded").split("(")[0] for l in logs)
    ts = sorted(l.get("block_timestamp") or "" for l in logs if l.get("block_timestamp"))
    print(f"   {label} {a}")
    print(f"      transactions sent to it: {c.get('transactions_count')}; events read: {len(logs)} ({page} pages)"
          + (f"; first {ts[0][:10]}, latest {ts[-1][:10]}" if ts else ""))
    for n, k in names.most_common(): print(f"         {n}: {k}")
    for l in logs:
        n = ((l.get("decoded") or {}).get("method_call") or "").split("(")[0]
        if n in SWAP_EVENTS: swap_logs.append((label, n, l))
print()

print("B. SWAP SETTINGS ON THE LIVE CONTRACT (pinned block)")
SEL = {"MIN_SWAP_DURATION()": "063150a3", "MAX_SWAP_DURATION()": "8b9b80c2"}
for f, sel in SEL.items():
    r = rpc("eth_call", [{"to": LIVE, "data": "0x" + sel}, PIN])
    if r and len(r) > 2:
        v = int(r, 16); print(f"   {f} = {v:,} seconds ({v / 3600:.1f} hours, {v / 86400:.2f} days)")
    else: print(f"   {f}: no answer ({r})")
print()

print("C. WHAT A SWAP WOULD PUBLISH: event fields in the live contract's verified ABI")
sc = fetch("live_contract_abi", f"{API}/smart-contracts/{LIVE}") or {}
abi = sc.get("abi") or []
print(f"   verified: {sc.get('is_verified')}, name: {sc.get('name')}, compiler: {sc.get('compiler_version')}")
for ev in ("SwapInitiated", "Settled", "SwapTimedOut", "CoinLocked", "CoinUnlocked", "Payment"):
    e = next((x for x in abi if x.get("type") == "event" and x.get("name") == ev), None)
    if not e: print(f"   {ev}: not in ABI"); continue
    fields = ", ".join(f"{i.get('name')} ({i.get('type')}{', indexed' if i.get('indexed') else ''})" for i in e.get("inputs", []))
    flag = [i.get("name") for i in e.get("inputs", []) if i.get("type") == "address" or re.search(r"amount|value|balance", i.get("name") or "", re.I)]
    print(f"   {ev}: {fields}")
    print(f"      address or amount fields: {', '.join(flag) if flag else 'none'}")
fn = [x.get("name") for x in abi if x.get("type") == "function" and re.search(r"swap|exchange|settle", x.get("name") or "", re.I)]
print(f"   swap-related functions: {', '.join(sorted(fn))}")
print()

print("D. NEWEST SWAP EVENTS ON ANY OF THE THREE CONTRACTS")
if not swap_logs: print("   none: no SwapInitiated, Settled or SwapTimedOut event has been emitted by any of the three contracts")
for label, n, l in sorted(swap_logs, key=lambda x: x[2].get("block_number") or 0, reverse=True)[:3]:
    print(f"   {n} in block {l.get('block_number'):,} ({l.get('block_timestamp')}) on {label}, tx {l.get('transaction_hash')}")
    for p in (l.get("decoded") or {}).get("parameters") or []:
        print(f"      {p.get('name')} ({p.get('type')}): {str(p.get('value'))[:90]}")
print()
print("SNAPSHOT FILES (SHA-256)")
for p in SAVED: print(f"   {hashlib.sha256(open(p, 'rb').read()).hexdigest()}  {p}")
OUT.close()
