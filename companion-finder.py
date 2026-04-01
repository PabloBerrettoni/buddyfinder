#!/usr/bin/env python3
"""
Companion Finder — finds a UUID that generates your desired Claude Code buddy.
Usage: python companion-finder.py <current-uuid> <species> <rarity>

species:  duck | goose | blob | cat | dragon | octopus | owl | penguin |
          turtle | snail | ghost | axolotl | capybara | cactus | robot |
          rabbit | mushroom | chonk
rarity:   common | uncommon | rare | epic | legendary
"""

import sys
import os
import json
import struct
import time
import uuid as uuid_mod

# ---------------------------------------------------------------------------
# Wyhash — matches Bun.hash() / Zig std.hash.Wyhash (default secrets)
# ---------------------------------------------------------------------------

_SECRET = [
    0xa0761d6478bd642f,
    0xe7037ed1a0b428db,
    0x8ebc6af09c88c6e3,
    0x589965cc75374cc3,
]
_M64 = 0xffff_ffff_ffff_ffff


def _wymul(a, b):
    r = (a & _M64) * (b & _M64)
    return r & _M64, (r >> 64) & _M64


def _wymix(a, b):
    lo, hi = _wymul(a, b)
    return lo ^ hi


def _r8(data, i): return struct.unpack_from("<Q", data, i)[0]
def _r4(data, i): return struct.unpack_from("<I", data, i)[0]
def _r3(data, i, k): return (data[i] << 16) | (data[i + (k >> 1)] << 8) | data[i + k - 1]


def wyhash(data: bytes, seed: int = 0) -> int:
    n = len(data)
    seed = (_wymix((seed ^ _SECRET[0]) & _M64, _SECRET[1])) & _M64

    if n <= 16:
        if n >= 4:
            d = (n >> 3) << 2
            a = (_r4(data, 0) << 32) | _r4(data, n - 4)
            b = (_r4(data, d) << 32) | _r4(data, n - 4 - d)
        elif n > 0:
            a = _r3(data, 0, n)
            b = 0
        else:
            a = b = 0
    else:
        i, off = n, 0
        if i > 48:
            see1, see2 = seed, seed
            while i > 48:
                seed = _wymix(_r8(data, off)      ^ _SECRET[1], _r8(data, off +  8) ^ seed)  & _M64
                see1 = _wymix(_r8(data, off + 16) ^ _SECRET[2], _r8(data, off + 24) ^ see1)  & _M64
                see2 = _wymix(_r8(data, off + 32) ^ _SECRET[3], _r8(data, off + 40) ^ see2)  & _M64
                off += 48
                i   -= 48
            seed = (seed ^ see1 ^ see2) & _M64
        while i > 16:
            seed = _wymix(_r8(data, off) ^ _SECRET[1], _r8(data, off + 8) ^ seed) & _M64
            i -= 16; off += 16
        a = _r8(data, off + i - 16)
        b = _r8(data, off + i - 8)

    a = (a ^ _SECRET[1]) & _M64
    b = (b ^ seed)        & _M64
    lo, hi = _wymul(a, b)
    return _wymix((lo ^ _SECRET[0] ^ n) & _M64, (hi ^ _SECRET[1]) & _M64) & _M64


# ---------------------------------------------------------------------------
# Mulberry32 PRNG
# ---------------------------------------------------------------------------

def mulberry32(seed: int):
    s = [seed & 0xffff_ffff]

    def _next() -> float:
        s[0] = (s[0] + 0x6d2b79f5) & 0xffff_ffff
        t = ((s[0] ^ (s[0] >> 15)) * (1 | s[0])) & 0xffff_ffff
        t = ((t + ((t ^ (t >> 7)) * (61 | t))) ^ t) & 0xffff_ffff
        return ((t ^ (t >> 14)) & 0xffff_ffff) / 4_294_967_296

    return _next


# ---------------------------------------------------------------------------
# Companion data (matches site constants exactly)
# ---------------------------------------------------------------------------

RARITIES     = ['common', 'uncommon', 'rare', 'epic', 'legendary']
RARITY_W     = {'common': 60, 'uncommon': 25, 'rare': 10, 'epic': 4, 'legendary': 1}
RARITY_FLOOR = {'common': 5, 'uncommon': 15, 'rare': 25, 'epic': 35, 'legendary': 50}
SPECIES      = ['duck','goose','blob','cat','dragon','octopus','owl','penguin',
                'turtle','snail','ghost','axolotl','capybara','cactus','robot',
                'rabbit','mushroom','chonk']
EYES         = ['·','✦','×','◉','@','°']
HATS         = ['none','crown','tophat','propeller','halo','wizard','beanie','tinyduck']
STAT_NAMES   = ['DEBUGGING','PATIENCE','CHAOS','WISDOM','SNARK']
SEED_SUFFIX  = 'friend-2026-401'


def _pick(rng, arr):
    return arr[int(rng() * len(arr))]


def _roll_rarity(rng):
    roll = rng() * 100
    for r in RARITIES:
        roll -= RARITY_W[r]
        if roll < 0:
            return r
    return 'common'


def generate_companion(uid: str) -> dict:
    h   = wyhash((uid + SEED_SUFFIX).encode())
    rng = mulberry32(h & 0xffff_ffff)

    rarity   = _roll_rarity(rng)
    species  = _pick(rng, SPECIES)
    eye      = _pick(rng, EYES)
    hat      = 'none' if rarity == 'common' else _pick(rng, HATS)
    shiny    = rng() < 0.01
    peak     = _pick(rng, STAT_NAMES)
    dump     = _pick(rng, STAT_NAMES)
    while dump == peak:
        dump = _pick(rng, STAT_NAMES)

    floor = RARITY_FLOOR[rarity]
    stats = {}
    for name in STAT_NAMES:
        if name == peak:
            stats[name] = min(100, floor + 50 + int(rng() * 30))
        elif name == dump:
            stats[name] = max(1, floor - 10 + int(rng() * 15))
        else:
            stats[name] = floor + int(rng() * 40)

    return {
        "rarity":  rarity,
        "stars":   "★" * (RARITIES.index(rarity) + 1),
        "species": species,
        "eye":     eye,
        "hat":     hat,
        "shiny":   shiny,
        "peak":    peak,
        "dump":    dump,
        "stats":   stats,
    }


def fmt(c: dict) -> str:
    shiny = " ✨" if c["shiny"] else ""
    stat_str = "  ".join(
        f"{'▲' if n == c['peak'] else '▼' if n == c['dump'] else ' '}{n} {c['stats'][n]}"
        for n in STAT_NAMES
    )
    return (f"{c['stars']} {c['rarity']} {c['species']}{shiny} | "
            f"eye:{c['eye']} hat:{c['hat']} | {stat_str}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

CLAUDE_JSON = os.path.expanduser("~/.claude.json")

USAGE = """\
Usage:
  python companion-finder.py check <uuid>
  python companion-finder.py find <species> <rarity>
  python companion-finder.py apply <uuid>

Commands:
  check   Show the buddy for a given UUID
  find    Search for a UUID that produces the desired buddy
  apply   Write the UUID to ~/.claude.json and reset the companion soul
          so Claude Code regenerates the name and personality on next launch

How to get your UUID:
  1. Run: cat ~/.claude.json | grep accountUuid

Species:  {species}
Rarity:   {rarities}
""".format(species=", ".join(SPECIES), rarities=", ".join(RARITIES))


def cmd_check(args):
    if len(args) != 1:
        print("Usage: python companion-finder.py check <uuid>")
        sys.exit(1)
    uid = args[0]
    c = generate_companion(uid)
    print(f"UUID:   {uid}")
    print(fmt(c))


def cmd_find(args):
    if len(args) != 2:
        print("Usage: python companion-finder.py find <species> <rarity>")
        sys.exit(1)

    target_species, target_rarity = args

    if target_species not in SPECIES:
        print(f'Unknown species: "{target_species}"  Valid: {", ".join(SPECIES)}')
        sys.exit(1)
    if target_rarity not in RARITIES:
        print(f'Unknown rarity: "{target_rarity}"  Valid: {", ".join(RARITIES)}')
        sys.exit(1)

    print(f"Searching for: {target_rarity} {target_species} ...")

    start    = time.time()
    attempts = 0

    while True:
        candidate = str(uuid_mod.uuid4())
        c = generate_companion(candidate)
        attempts += 1

        if c["species"] == target_species and c["rarity"] == target_rarity:
            elapsed = (time.time() - start) * 1000
            print(f"Found in {attempts:,} attempts ({elapsed:.0f}ms)\n")
            print(f"UUID:   {candidate}")
            print(fmt(c))
            print(f"\nTo apply:  python companion-finder.py apply {candidate}")
            break

        if attempts % 100_000 == 0:
            print(f"  {attempts:,} attempts...", end="\r", flush=True)


def cmd_apply(args):
    if len(args) != 1:
        print("Usage: python companion-finder.py apply <uuid>")
        sys.exit(1)
    new_uuid = args[0]

    with open(CLAUDE_JSON) as f:
        data = json.load(f)

    old_uuid = data.get("oauthAccount", {}).get("accountUuid", "(none)")
    data["oauthAccount"]["accountUuid"] = new_uuid
    data.pop("companion", None)

    with open(CLAUDE_JSON, "w") as f:
        json.dump(data, f, indent=2)

    c = generate_companion(new_uuid)
    print(f"Applied.")
    print(f"  old UUID: {old_uuid}")
    print(f"  new UUID: {new_uuid}")
    print(f"  buddy:    {fmt(c)}")
    print(f"\nCompanion soul cleared — Claude Code will generate a new name and")
    print(f"personality for your {c['species']} on next launch.")


def main():
    if len(sys.argv) < 2:
        print(USAGE)
        sys.exit(1)

    cmd  = sys.argv[1]
    args = sys.argv[2:]

    if cmd == "check":
        cmd_check(args)
    elif cmd == "find":
        cmd_find(args)
    elif cmd == "apply":
        cmd_apply(args)
    else:
        print(USAGE)
        sys.exit(1)


if __name__ == "__main__":
    main()
