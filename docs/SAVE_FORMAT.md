# Save format v0

**Ticket:** A4 · **Status:** stub for Alpha (M0)  
**Companion:** ledger shape in `docs/SIM_API.md` §6.4 (`export_ledger`). This file owns the **on-disk / transfer blob** only — do not treat presentation extras as sim truth.

Player-facing save UX (slots, autosave metaphors, confirmation copy) is **director-gated**. This stub locks the engineering schema so roundtrips can be tested without committing that UX.

---

## 1. Goals

1. Persist sim ledger + clock so `import_save` → `export_ledger` round-trips conserved accounts and `time_h`.
2. Allow a separate `presentation` bag for camera/UI extras later — never the source of kg/mol.
3. Fail closed: unknown or mismatched `schema` rejects import with a structured error.

---

## 2. Top-level blob

Schema id: **`watney.save.v0`**

```text
{
  "schema": "watney.save.v0",
  "sim": <LedgerSnapshot>,       // exactly export_ledger() shape
  "clock": {
    "paused": bool,
    "time_scale": float          // must be > 0 when present
  },
  "presentation": Dictionary     // optional; default {}
}
```

| Field | Required | Notes |
|-------|----------|--------|
| `schema` | yes | Must equal `watney.save.v0` |
| `sim` | yes | Ledger snapshot; see §3 |
| `clock` | yes | Habitat pause / scale; `time_h` lives in `sim` |
| `presentation` | no | Opaque to Sim; ignored for conservation |

No mesh node paths, no PackedScene refs, no absolute OS paths inside `sim`.

---

## 3. Ledger snapshot (`sim`)

Must match Sim API `export_ledger()`:

```text
{
  "schema": "watney.ledger.v0",
  "time_h": float,               // hours since scenario epoch; >= 0
  "accounts": {
    "account.id": number|bool|string,
    ...
  },
  "meta": {
    "crop_ids": [String, ...],
    "system_ids": [String, ...],
    "plant_ids": [String, ...]
  }
}
```

Account id grammar and units are owned by `docs/SIM_API.md` §4. v0 stub may ship a **minimal fixture** subset for tests; full Alpha account coverage lands with B2/B5.

---

## 4. API mapping

| Call | Role |
|------|------|
| `export_ledger()` | Pure sim snapshot (`watney.ledger.v0`) |
| `export_save()` | Builds `watney.save.v0` from current sim + clock (+ empty `presentation` unless caller merges extras) |
| `import_save(blob)` | Validates schema; restores ledger accounts, `time_h`, and clock flags |

`import_save` result envelope (aligned with command results):

```text
{ "ok": bool, "error": String|null, "data": Dictionary }
```

Stable `error` strings for this stub: `invalid_args`, `unknown_schema`, `invalid_ledger`.

After a successful import, a following `export_ledger()` must deep-equal the imported `sim` for accounts, `time_h`, `schema`, and `meta` (order-insensitive key compare is acceptable; values must match).

---

## 5. Out of scope (v0 stub)

| Topic | Owner |
|-------|--------|
| Save slots / file picker / steam cloud | Director + later ticket |
| Compression / encryption | Not Alpha |
| Migrating v0 → v1 | Future format bump; keep `schema` string |
| Rewriting `docs/SIM_API.md` | Forbidden for A4; link only |

---

## 6. Verify

Headless roundtrip stub (see `docs/HOW_TO_RUN.md`):

```powershell
& "D:\SteamLibrary\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe" --path "<repo>\game" --headless -s res://tests/run_tests.gd
```

Expect a PASS line for save roundtrip and process exit code **0**.
