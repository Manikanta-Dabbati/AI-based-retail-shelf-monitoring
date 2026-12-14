# Retail Shelf Monitoring engineering notes

## The problem

Compare camera observations with verified stock using Python and FastAPI.

## Treat observations as evidence

Camera inference updates the visual observation and flags discrepancies. A verified physical adjustment owns the ledger update. This protects stock values from noisy frames and requires human review of disagreements.

## Implementation

[backend/app/services/inventory_service.py](../../backend/app/services/inventory_service.py)

```mermaid
flowchart LR
  Image --> Detector --> Observation --> Review
  Audit --> Ledger
```

## Verification

Install backend/requirements-ci.txt in a fresh Python environment and run python backend/check_inventory.py. Full detector setup has additional model dependencies.

## Limits

The ledger fixture does not measure detector accuracy. Dataset and model rights require project-specific review before reuse.

## Attribution and scope

The repository records the implementation and history. These notes explain the code. Individual feature ownership and independent interview performance have not been assessed. Frameworks, models and datasets retain their own terms. See existing notices. Documentation and configuration improvements were prepared with OpenAI Codex.
