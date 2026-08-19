# Repository Review Test Service

A compact, dependency-light Python service that models authorization, tenant
isolation, orders, pagination, webhook delivery, caching, repositories, and
rate limiting.

## Requirements

- Python 3.11 or newer
- pytest 8 or newer for the test suite

## Install

```powershell
python -m pip install -e ".[test]"
```

## Run the tests

```powershell
python -m pytest
```

The service uses in-memory adapters so the tests do not require a database,
network access, or external credentials.
