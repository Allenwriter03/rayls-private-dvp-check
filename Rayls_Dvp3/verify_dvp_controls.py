"""
How can two banks settle tokenized assets on-chain without revealing their balances to each other?
RUN 3: read-only check of the take-back controls and the swap contract's state on the Rayls Public Chain testnet
(chain ID 7295799). No wallet, nothing signed or sent.

  A. For the 4 swap transactions and the 6 control transactions (2 note splits, 2 offers, 2 take-backs):
     status, block, time, sender, contract called, every event by name, the swap event fields (commitB),
     the relay fee (FeeSettled), token transfers, and a full-text search of each record for both wallets.
  B. Matching: each control offer's commitB must come back in a Reclaimed event in its take-back, with no
     Settled event; each swap offer's commitB must come back in a Settled event.
  C. Contract state at one pinned block (eth_call on RelayedPrivateSwaps): closed(commitB) for all 4 offers,
     MIN_DURATION, NO_DEADLINE, and that its gas forwarder points at the EnygmaRelay these transactions called.

Every raw response is saved to ./snapshot_dvp3/ and its SHA-256 printed at the end.
Run in an EMPTY folder, once:   python verify_dvp_controls.py
Writes output_dvp3.txt itself. Python 3, standard library only.
"""
import json, os, re, time, hashlib, urllib.request, datetime as dt
from collections import Counter

RPC = "https://testnet-rpc.rayls.com"
API = "https://testnet-explorer.rayls.com/api/v2"
SWAPS = "0x6980b68Ba0e43636dEcA7335360A8c2915acdd40"   # RelayedPrivateSwaps
RELAY = "0x57029f958917C80Db8cce0ab02d380fE9778B6c3"   # EnygmaRelay
WALLETS = {"@wallet_101": "0x7d1cc529d4ea681b987d80c38fce5a1736afad69",
           "@z": "0xb1a551a0ff6058961c40e86e89d5e8a9a8338d79"}
TXS = [  # (label, kind, hash)
    ("Swap 1 offer (@wallet_101)", "offer", "0x2c4751ea5a28289cb16b9b44ffe52cc8f90a296ae2ebc31ca1c82cf151a127bd"),
    ("Swap 2 offer (@wallet_101)", "offer", "0x7b2fdfed45949a97a93e658d3d9b15bca1d56b1f95c0195cd41f054a67050126"),
    ("Swap 2 settlement (@z)", "settle", "0xe3d77b6d0df8fb554a1a0af2abac639ab6525594e014e9224f788d4cf62099f7"),
    ("Swap 1 settlement (@z)", "settle", "0xe4820eb103c9e3fca177e7355ea5addcaeaa73c5509d64d110d0d2f8faa784ad"),
    ("Note split before swap 1 (@wallet_101)", "split", "0xe40a8823950463f9fda9ab0d8d2531d8bf55289802744be6f8d87ee105bfa009"),
    ("Note split before control 1 (@wallet_101)", "split", "0x5c778680e9d53f2f8c0a88de9fd88f8b68f4fcd2511d66b78c95dea2cae38675"),
    ("Control 1 offer (@wallet_101)", "offer", "0xfb254f29e01429ce87fb82b0b0b0b3ff00339ad455f6aa1d5f177d994e8acf25"),
    ("Control 1 take-back (@wallet_101)", "takeback", "0x1d8b53ecb611ef68cb01706c7d8e13491ff2747bd11d7216bb801d542fe55a69"),
    ("Control 2 offer (@z)", "offer", "0x3ba6cea25387ba8767dfc35a6d306448ebc479cfb0539b14cb0a41f4ac30d0c8"),
    ("Control 2 take-back (@z)", "takeback", "0x51cfc2651cfe1d7548b767597db097c5e4d837ed916f6dc74e21e9b46dadd1ef"),
]
SEL = {"closed(uint256)": "5c959b62", "MIN_DURATION()": "b6a6d177", "NO_DEADLINE()": "a693ac64",
       "FORWARDER()": "ca2ad973", "relay()": "b59589d1"}

os.makedirs("snapshot_dvp3", exist_ok=True)
OUT = open("output_dvp3.txt", "w", encoding="utf-8")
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
    p = f"snapshot_dvp3/{N[0]:03d}_{re.sub(r'[^A-Za-z0-9_.-]', '_', name)}.json"
    json.dump({"url": url, "body": body.decode() if body else None, "response": out,
               "error": None if out is not None else str(last)}, open(p, "w"), indent=1)
    SAVED.append(p)
    return out
def rpc(method, params, name=None):
    r = fetch(name or f"rpc_{method}", RPC, json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode())
    return (r or {}).get("result")
def call(to, sel, arg=None, name=None):
    data = "0x" + sel + (format(arg, "064x") if arg is not None else "")
    r = rpc("eth_call", [{"to": to, "data": data}, PIN], name)
    return int(r, 16) if r and len(r) > 2 else None
def ev(l): return ((l.get("decoded") or {}).get("method_call") or "undecoded").split("(")[0]
def par(l, n):
    for p in (l.get("decoded") or {}).get("parameters") or []:
        if p.get("name") == n: return p.get("value")
def rls(v): return f"{int(v) / 1e18:,.2f}"

print("Take-back controls and swap contract state, Rayls Public Chain testnet")
print(f"run at {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M} UTC")
cid = rpc("eth_chainId", [])
blk = rpc("eth_getBlockByNumber", ["latest", False])
PIN = blk["number"]
print(f"   chain ID {int(cid, 16)} ({'matches' if int(cid, 16) == 7295799 else 'DOES NOT MATCH'} 7295799), pinned to block "
      f"{int(PIN, 16):,} ({dt.datetime.fromtimestamp(int(blk['timestamp'], 16), dt.timezone.utc):%Y-%m-%d %H:%M:%S} UTC)")
print()

print("A. THE 10 TRANSACTIONS")
offers, settled, reclaimed = {}, set(), set()
for label, kind, h in TXS:
    tx = fetch(f"tx_{h[:10]}", f"{API}/transactions/{h}") or {}
    lg = fetch(f"logs_{h[:10]}", f"{API}/transactions/{h}/logs") or {}
    tt = fetch(f"transfers_{h[:10]}", f"{API}/transactions/{h}/token-transfers") or {}
    logs = lg.get("items", []); tts = tt.get("items", [])
    blob = (json.dumps(tx) + json.dumps(lg) + json.dumps(tt)).lower()
    names = Counter(ev(l) for l in logs)
    print(f"   {label}")
    print(f"      tx {h}")
    print(f"      status {tx.get('status')} / {tx.get('result')}, block {tx.get('block_number') or tx.get('block')}, {tx.get('timestamp')}")
    print(f"      from {(tx.get('from') or {}).get('hash')} to {(tx.get('to') or {}).get('hash')} ({(tx.get('to') or {}).get('name')})")
    print(f"      events: " + ", ".join(f"{n} x{k}" for n, k in names.most_common()))
    for l in logs:
        n = ev(l); a = (l.get("address") or {}).get("hash", "").lower()
        if a != SWAPS.lower():
            if n == "FeeSettled":
                print(f"      FeeSettled: total {rls(par(l,'amount'))} RLS = relayer {rls(par(l,'relayerPart'))} + treasury {rls(par(l,'treasuryPart'))}")
            continue
        cb = str(par(l, "commitB"))
        if n == "Offered": offers[cb] = label; print(f"      Offered commitB {cb[:24]}..., deadline {par(l,'deadline')}")
        if n == "Settled": settled.add(cb); print(f"      Settled commitB {cb[:24]}...")
        if n == "Reclaimed": reclaimed.add(cb); print(f"      Reclaimed commitB {cb[:24]}...")
    for t in tts:
        print(f"      token transfer: {(t.get('from') or {}).get('hash')} -> {(t.get('to') or {}).get('hash')}: "
              f"{rls((t.get('total') or {}).get('value') or 0)} {(t.get('token') or {}).get('symbol')}")
    for w, a in WALLETS.items():
        print(f"      {w} {a[:6]}...{a[-4:]} appears {blob.count(a[2:].lower())} times in this record")
    time.sleep(0.3)
print()

print("B. MATCHING OFFERS TO HOW THEY CLOSED")
for cb, label in offers.items():
    s, r = cb in settled, cb in reclaimed
    print(f"   {label}: commitB {cb[:24]}... -> {'Settled' if s else ''}{' and ' if s and r else ''}{'Reclaimed' if r else ''}{'still open' if not (s or r) else ''}")
print()

print("C. RelayedPrivateSwaps STATE AT THE PINNED BLOCK")
for cb, label in offers.items():
    v = call(SWAPS, SEL["closed(uint256)"], int(cb), f"call_closed_{cb[:10]}")
    print(f"   closed(commitB of {label}) = {bool(v) if v is not None else 'no answer'}")
v = call(SWAPS, SEL["MIN_DURATION()"], None, "call_MIN_DURATION")
print(f"   MIN_DURATION() = {v} seconds" + (f" ({v/60:.0f} minutes)" if v else ""))
v = call(SWAPS, SEL["NO_DEADLINE()"], None, "call_NO_DEADLINE")
print(f"   NO_DEADLINE() = {'2^256 - 1 (an offer may stay open until taken back)' if v == 2**256 - 1 else v}")
fwd = call(SWAPS, SEL["FORWARDER()"], None, "call_FORWARDER")
if fwd is not None:
    fa = "0x" + format(fwd, "040x")
    rl = call(fa, SEL["relay()"], None, "call_forwarder_relay")
    ra = "0x" + format(rl, "040x") if rl is not None else None
    print(f"   FORWARDER() = {fa}; its relay() = {ra} ({'matches' if ra and ra.lower() == RELAY.lower() else 'DOES NOT MATCH'} EnygmaRelay {RELAY})")
print()
print("SNAPSHOT FILES (SHA-256)")
for p in SAVED: print(f"   {hashlib.sha256(open(p, 'rb').read()).hexdigest()}  {p}")
OUT.close()
