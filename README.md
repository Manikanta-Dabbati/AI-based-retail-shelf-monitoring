![Retail Shelf Monitoring · Camera counts and verified stock](docs/portfolio/banner.png)

# Retail Shelf Monitoring

Compare camera observations with verified stock using Python and FastAPI.

[View demonstration](https://manikanta-dabbati.github.io/mr-j3-portfolio/#AI-based-retail-shelf-monitoring) · [Engineering notes](docs/portfolio/CASE-STUDY.md) · [Implementation](backend/app/services/inventory_service.py)

![Retail Shelf Monitoring application screen](docs/portfolio/result.png)

*Existing repository screenshot using demo inventory.*

## Engineering decision

Treat observations as evidence. Camera inference updates the visual observation and flags discrepancies. A verified physical adjustment owns the ledger update. This protects stock values from noisy frames and requires human review of disagreements.

## Run and verify

Install backend/requirements-ci.txt in a fresh Python environment and run python backend/check_inventory.py. Full detector setup has additional model dependencies.

## Current limits

The ledger fixture does not measure detector accuracy. Dataset and model rights require project-specific review before reuse.

## Further reading

[Detailed setup and original documentation](docs/REFERENCE.md) · [Change history](https://github.com/Manikanta-Dabbati/AI-based-retail-shelf-monitoring/commits/main)

Paths in the original documentation are relative to the repository root.
