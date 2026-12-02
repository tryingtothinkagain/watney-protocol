# Sim API (stub)

Normative contract will be filled by ticket **A2**. Until then:

- Hidden plant/resource state lives in Sim, not on meshes.
- Player observations require instruments or explicit panels.
- Ledgers use named accounts; no silent mass deletion.

## Placeholder surface

- `advance_time(hours)`
- `get_observation(path)`
- `apply_command(name, args)`
- `export_ledger()` / `import_save(blob)`