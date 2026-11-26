"""Fetch the remaining marks, slowly, and stop cleanly on rate limiting.

Wikimedia returns 429 when asked too fast. This waits it out, retries once, and
records exactly what it could not get, so the library is never left half-written.
"""
import subprocess
import sys
import time
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
BASE = "https://upload.wikimedia.org/wikipedia/commons/"
UA = "rollup-faceless-vertical/1.0 (logo library; contact therollup.co)"

MARKS = [
    ("ethereum",      "0/0c/Ethereum_logo_2014.svg",            "ETHEREUM"),
    ("tether",        "9/9d/Tether_Logo.svg",                   "TETHER"),
    ("binance",       "1/1a/Binance_Logo.svg",                  "BINANCE"),
    ("uniswap",       "e/e5/Uniswap_Logo.svg",                  "UNISWAP"),
    ("tesla",         "b/bb/Tesla_T_symbol.svg",                "TESLA"),
    ("apple",         "f/fa/Apple_logo_black.svg",              "APPLE"),
    ("microsoft",     "9/96/Microsoft_logo_%282012%29.svg",     "MICROSOFT"),
    ("amazon",        "a/a9/Amazon_logo.svg",                   "AMAZON"),
    ("meta",          "7/7b/Meta_Platforms_Inc._logo.svg",      "META"),
    ("dow-jones",     "8/8c/Dow_Jones_Logo.svg",                "DOW JONES"),
    ("goldman-sachs", "e/ef/Goldman_Sachs_2022_Black.svg",      "GOLDMAN SACHS"),
    ("coinbase",      "1/1a/Coinbase.svg",                      "COINBASE"),
    ("microstrategy", "1/1c/MicroStrategy_logo.svg",            "MICROSTRATEGY"),
    ("jpmorgan",      "e/ed/Chase_logo_2007.svg",               "JPMORGAN"),
    ("fidelity",      "b/b6/Logo_Fidelity_2011-09-12.svg",      "FIDELITY"),
    ("cardano",       "5/5c/Coin-ada-big.svg",                  "CARDANO"),
    ("circle",        "6/6b/Circle_USDC_Logo.svg",              "USDC"),
    ("solana",        "3/3a/Solana_logo.svg",                   "SOLANA"),
    ("chainlink",     "d/d2/Chainlink_logo.svg",                "CHAINLINK"),
    ("aave",          "2/2c/Aave_Logo.svg",                     "AAVE"),
    ("sp-500",        "0/08/S%26P_500_logo.svg",                "S&P 500"),
    ("vanguard",      "d/d8/Vanguard_Group_logo.svg",           "VANGUARD"),
    ("blackrock",     "4/4c/BlackRock_logo.svg",                "BLACKROCK"),
]


def head(url):
    r = subprocess.run(["curl", "-sS", "-o", "NUL", "-w", "%{http_code}",
                        "-A", UA, url], capture_output=True, text=True)
    return (r.stdout or "").strip()


added, failed = [], []
pause = 2.0

for key, path, label in MARKS:
    url = BASE + path
    code = head(url)
    if code == "429":
        print(f"       rate limited; waiting 30s")
        time.sleep(30)
        code = head(url)
    if code != "200":
        failed.append((key, code))
        print(f"MISS {key:16} {code}")
        time.sleep(pause)
        continue
    r = subprocess.run([sys.executable, str(SKILL / "scripts" / "logos.py"), "fetch",
                        key, "--url", url,
                        "--licence", "nominative use (Wikimedia Commons)",
                        "--text", label], capture_output=True, text=True)
    if r.returncode == 0:
        added.append(key)
        print(f"ok   {key:16} {label}")
        pause = 2.0
    else:
        failed.append((key, (r.stderr or "").strip()[:50]))
        print(f"FAIL {key:16} {(r.stderr or '').strip()[:50]}")
    time.sleep(pause)

print(f"\n{len(added)} added this pass, {len(failed)} still missing")
for k, why in failed:
    print(f"  {k:16} {why}")
