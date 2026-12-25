"""
How can two banks settle tokenized assets on-chain without revealing their balances to each other?
RUN 2: read-only check of my two Enygma Public DvP swaps on the Rayls Public Chain testnet (23 Dec 2026).
No wallet, nothing signed or sent.

  A. For each of my 4 transactions: time, block, sender, contract, and every event by contract and name.
  B. Offers and settlements: the commitA / commitB / deadline of each Offered event, and which Settled
     event carries the same commitment, so we see how long each swap took to settle.
  C. What an outsider can read: every token transfer, and a full-text search of each record
     (transaction, logs, token transfers) for my wallet addresses.
  D. RelayedPrivateSwaps, the contract that recorded the offers: all its events since deployment, by name,
     and the fields its Offered and Settled events publish (from the verified ABI, if verified).

Every raw response is saved to ./snapshot_dvp2/ and its SHA-256 printed at the end.
Run in an EMPTY folder, once:   python verify_dvp_swaps.py
Add more wallets to search for with:  --wallet 0x... (repeatable). Writes output_dvp2.txt itself.
"""
import json, os, re, sys, time, hashlib, urllib.request, datetime as dt
from collections import Counter

RPC = "https://testnet-rpc.rayls.com"
API = "https://testnet-explorer.rayls.com/api/v2"
SWAPS = "0x6980b68Ba0e43636dEcA7335360A8c2915acdd40"   # RelayedPrivateSwaps
TXS = ["0x2c4751ea5a28289cb16b9b44ffe52cc8f90a296ae2ebc31ca1c82cf151a127bd",
       "0x7b2fdfed45949a97a93e658d3d9b15bca1d56b1f95c0195cd41f054a67050126",
       "0xe3d77b6d0df8fb554a1a0af2abac639ab6525594e014e9224f788d4cf62099f7",
       "0xe4820eb103c9e3fca177e7355ea5addcaeaa73c5509d64d110d0d2f8faa784ad"]
WALLETS = {"my wallet": "0x7d1cc529d4ea681b987d80c38fce5a1736afad69",
           "my second wallet": "0xb1a551a0ff6058961c40e86e89d5e8a9a8338d79"}
for i, a in enumerate(sys.argv):
    if a == "--wallet" and i + 1 < len(sys.argv): WALLETS[f"extra wallet {len(WALLETS) - 1}"] = sys.argv[i + 1].lower()

os.makedirs("snapshot_dvp2", exist_ok=True)
OUT = open("output_dvp2.txt", "w", encoding="utf-8")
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
    p = f"snapshot_dvp2/{N[0]:03d}_{re.sub(r'[^A-Za-z0-9_.-]', '_', name)}.json"
    json.dump({"url": url, "body": body.decode() if body else None, "response": out,
               "error": None if out is not None else str(last)}, open(p, "w"), indent=1)
    SAVED.append(p)
    return out
def rpc(method, params):
    r = fetch(f"rpc_{method}", RPC, json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode())
    return (r or {}).get("result")
def ev(l): return (((l.get("decoded") or {}).get("method_call")) or "undecoded").split("(")[0]
def par(l): return {p.get("name"): p.get("value") for p in (l.get("decoded") or {}).get("parameters") or []}
def name(a): return ((a or {}).get("name") or "") + " " + ((a or {}).get("hash") or "")

print("Enygma Public DvP check: my two swaps on the Rayls Public Chain testnet")
print(f"run at {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M} UTC")
cid = rpc("eth_chainId", []); blk = rpc("eth_getBlockByNumber", ["latest", False])
print(f"   chain ID {int(cid, 16)} ({'matches' if int(cid, 16) == 7295799 else 'DOES NOT MATCH'} 7295799), latest block "
      f"{int(blk['number'], 16):,} ({dt.datetime.fromtimestamp(int(blk['timestamp'], 16), dt.timezone.utc):%Y-%m-%d %H:%M:%S} UTC)")
print()

offers, settles, recs = [], [], {}
print("A. MY 4 TRANSACTIONS")
for h in TXS:
    tx = fetch(f"tx_{h[:10]}", f"{API}/transactions/{h}") or {}
    lg = fetch(f"logs_{h[:10]}", f"{API}/transactions/{h}/logs") or {}
    tt = fetch(f"transfers_{h[:10]}", f"{API}/transactions/{h}/token-transfers") or {}
    logs = lg.get("items", []); recs[h] = (tx, logs, tt.get("items", []))
    print(f"   {h}")
    print(f"      {tx.get('timestamp')}  block {tx.get('block_number') or tx.get('block')}  status {tx.get('status') or tx.get('result')}")
    print(f"      sent by {name(tx.get('from'))}  to {name(tx.get('to'))}  method {tx.get('method')}")
    c = Counter(f"{(l.get('address') or {}).get('name') or (l.get('address') or {}).get('hash')}: {ev(l)}" for l in logs)
    for k, v in c.items(): print(f"         {k} x{v}")
    for l in logs:
        if ev(l) == "Offered": offers.append((h, tx.get("timestamp"), par(l)))
        if ev(l) == "Settled": settles.append((h, tx.get("timestamp"), par(l)))
print()

print("B. OFFERS AND SETTLEMENTS")
for h, t, p in offers:
    dl = p.get("deadline")
    dls = dt.datetime.fromtimestamp(int(dl), dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC") if dl else "?"
    print(f"   Offered in {h[:12]}… at {t}: commitA {str(p.get('commitA'))[:16]}…  commitB {str(p.get('commitB'))[:16]}…  deadline {dls}")
    print(f"      fields: {', '.join(p.keys())}")
    m = [s for s in settles if set(map(str, s[2].values())) & {str(p.get('commitA')), str(p.get('commitB'))}]
    for sh, st, sp in m:
        try:
            secs = (dt.datetime.fromisoformat(st.replace('Z', '+00:00')) - dt.datetime.fromisoformat(t.replace('Z', '+00:00'))).total_seconds()
        except Exception: secs = None
        print(f"      -> Settled in {sh[:12]}… at {st}" + (f", {secs / 60:.1f} minutes after the offer" if secs is not None else ""))
        print(f"         Settled fields: {', '.join(f'{k}={str(v)[:16]}…' for k, v in sp.items())}")
    if not m: print("      -> no matching Settled event among these 4 transactions")
print()

print("C. WHAT AN OUTSIDER CAN READ")
for h, (tx, logs, tt) in recs.items():
    blob = json.dumps([tx, logs, tt]).lower()
    print(f"   {h[:12]}…")
    for t in tt:
        v = (t.get("total") or {}).get("value"); dec = int((t.get("total") or {}).get("decimals") or 18)
        print(f"      token transfer: {name(t.get('from'))} -> {name(t.get('to'))}  "
              f"{int(v) / 10 ** dec if v else v} {(t.get('token') or {}).get('symbol')}")
    for label, a in WALLETS.items():
        print(f"      {label} {a[:6]}…{a[-4:]} appears {blob.count(a[2:].lower())} time(s)")
print()

print("D. RelayedPrivateSwaps", SWAPS)
items, params, page = [], "", 0
while True:
    page += 1
    d = fetch(f"swaps_logs_p{page:02d}", f"{API}/addresses/{SWAPS}/logs{params}")
    if not d: break
    items += d.get("items", [])
    nxt = d.get("next_page_params")
    if not nxt or page >= 80: break
    params = "?" + "&".join(f"{k}={v}" for k, v in nxt.items()); time.sleep(0.3)
ts = sorted(l.get("block_timestamp") or "" for l in items if l.get("block_timestamp"))
print(f"   events read: {len(items)} ({page} pages)" + (f", first {ts[0]}, latest {ts[-1]}" if ts else ""))
for k, v in Counter(ev(l) for l in items).most_common(): print(f"      {k}: {v}")
sc = fetch("swaps_contract", f"{API}/smart-contracts/{SWAPS}") or {}
print(f"   verified: {sc.get('is_verified')}, name: {sc.get('name')}")
for e in [x for x in (sc.get("abi") or []) if x.get("type") == "event" and x.get("name") in ("Offered", "Settled", "Cancelled", "Expired", "EncryptedNote")]:
    print(f"      {e['name']}: " + ", ".join(f"{i.get('name')} ({i.get('type')})" for i in e.get("inputs", [])))
print()
print("SNAPSHOT FILES (SHA-256)")
for p in SAVED: print(f"   {hashlib.sha256(open(p, 'rb').read()).hexdigest()}  {p}")
OUT.close()
