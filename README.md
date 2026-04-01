# buddyfinder

Find or inspect your Claude Code companion by brute-forcing UUID inputs to the deterministic hash pipeline.

---

## How it works

### The companion pipeline

Claude Code generates your buddy deterministically from your `accountUuid`. No companion data is stored — it is re-derived from the UUID every time.

```
userId  =  config.oauthAccount.accountUuid
seed    =  wyhash(userId + "friend-2026-401")  →  32-bit integer
rng     =  Mulberry32(seed)

rarity   =  rng()   →  weighted pick   (common 60 / uncommon 25 / rare 10 / epic 4 / legendary 1)
species  =  rng()   →  uniform pick    (18 species)
eye      =  rng()   →  uniform pick    (6 eye styles)
hat      =  rng()   →  uniform pick    (8 hats, skipped for common → always "none")
shiny    =  rng()   →  < 0.01
peakStat =  rng()   →  uniform pick    (DEBUGGING / PATIENCE / CHAOS / WISDOM / SNARK)
dumpStat =  rng()   →  uniform pick    (re-rolled until different from peak)
stats    =  rng() × 5  →  one roll per stat, scaled by rarity floor
```

### Why this is brute-forceable

**Wyhash** is a non-cryptographic hash designed for speed, not security. It has no preimage resistance — given an output, finding an input is trivial for constrained input spaces.

**Mulberry32** is a 32-bit PRNG seeded by the masked wyhash output (`& 0xFFFFFFFF`). That means only ~4.3 billion possible seeds exist total.

Combined: the entire companion space is ~4.3 billion entries. Finding a UUID that produces a specific species+rarity takes a few hundred random tries on average (milliseconds in Python, microseconds in a compiled language).

### The attack

The source comment says *"editing `config.companion` can't fake a rarity"* — and that's true. The companion object itself is never stored. But the UUID is the input to the hash, and the UUID *is* stored and editable. Changing the UUID changes the hash, which changes the seed, which changes the companion. The output is guarded; the input is wide open.

---

## Usage

```bash
# See what buddy a UUID generates
python companion-finder.py check <uuid>

# Find a UUID that generates the buddy you want
python companion-finder.py find <species> <rarity>

# Apply a UUID — updates ~/.claude.json and resets the companion soul
python companion-finder.py apply <uuid>
```

### Get your current UUID

```bash
cat ~/.claude.json | grep accountUuid
```

Look for: `"oauthAccount": { "accountUuid": "your-uuid-here" }`

### Typical flow

```bash
# 1. find your god roll
python companion-finder.py find dragon legendary

# 2. apply it in one shot
python companion-finder.py apply <uuid-from-find>
```

`apply` does two things atomically:
- Updates `oauthAccount.accountUuid` in `~/.claude.json`
- Removes the `companion` block (name, personality, hatchedAt)

Claude Code regenerates the name and personality for the new species on next launch.

---

## Species

`duck` `goose` `blob` `cat` `dragon` `octopus` `owl` `penguin` `turtle` `snail` `ghost` `axolotl` `capybara` `cactus` `robot` `rabbit` `mushroom` `chonk`

## Rarity

| Rarity    | Weight | Stars     |
|-----------|--------|-----------|
| common    | 60%    | ★         |
| uncommon  | 25%    | ★★        |
| rare      | 10%    | ★★★       |
| epic      | 4%     | ★★★★      |
| legendary | 1%     | ★★★★★     |
