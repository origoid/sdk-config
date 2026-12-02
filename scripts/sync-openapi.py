#!/usr/bin/env python3
"""Sync documentaciones/openapi.json (canonical) → sdk-config/fern/openapi/openapi.json

The docs copy (mintlify-poc) may omit operations that are not listed publicly,
so it must not be the source for the SDKs.

Strips x-codeSamples extensions which break fern-typescript-node-sdk.
Docs site (Mintlify) keeps them — only the SDK generator copy is stripped.

Usage:
  python3 scripts/sync-openapi.py
  # or from sdk-config root:
  ./scripts/sync-openapi.py
"""
import json
from pathlib import Path

SRC = Path("/Users/macbook/Dessarrollos/documentaciones/openapi.json")
DST = Path(__file__).resolve().parent.parent / "fern" / "openapi" / "openapi.json"


def main() -> int:
    if not SRC.exists():
        print(f"ERROR: source not found: {SRC}")
        return 1

    with SRC.open() as f:
        spec = json.load(f)

    stripped = 0
    for path, methods in spec.get("paths", {}).items():
        for method, op in methods.items():
            if isinstance(op, dict) and "x-codeSamples" in op:
                op.pop("x-codeSamples")
                stripped += 1

    # Extract the inline Envelope.status enum into a named EnvelopeStatus
    # component. Fern otherwise derives a per-tag-package `EnvelopeStatus`
    # from the inline enum and they collide across packages
    # (socialSecurity/biometrics/banking/...). A named $ref is generated once.
    schemas = spec.setdefault("components", {}).setdefault("schemas", {})
    env_status = schemas.get("Envelope", {}).get("properties", {}).get("status")
    extracted = False
    if isinstance(env_status, dict) and "enum" in env_status and "$ref" not in env_status:
        schemas["EnvelopeStatus"] = env_status
        schemas["Envelope"]["properties"]["status"] = {
            "$ref": "#/components/schemas/EnvelopeStatus"
        }
        extracted = True

    DST.parent.mkdir(parents=True, exist_ok=True)
    with DST.open("w") as f:
        json.dump(spec, f, indent=2, ensure_ascii=False)
        f.write("\n")

    print(f"Synced {SRC} → {DST}")
    print(f"Stripped x-codeSamples from {stripped} operations.")
    print(f"Extracted EnvelopeStatus component: {extracted}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
