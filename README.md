# FloodGate

A distributed, multi-tenant rate limiting API gateway.

*Control the flow.*

## Quick Start

```bash
# Setup
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Run
uvicorn app.main:app --reload

# Test
curl http://localhost:8080/health
```

## Features (Planned)

- [ ] Token bucket / sliding window algorithms
- [ ] Redis-backed distributed limiting
- [ ] Multi-tenant support
- [ ] Graceful degradation
- [ ] Prometheus metrics
