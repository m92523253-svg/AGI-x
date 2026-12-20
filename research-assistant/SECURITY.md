# Security notes

- No API keys, tokens, private keys or signing credentials are committed.
- Android release manifest disallows cleartext traffic; the debug manifest allows HTTP for local development only.
- Provider credentials are read from backend environment variables.
- The application has no arbitrary shell execution endpoint.
- GitHub inspection is read-only.
- Experiment records are designs only; no arbitrary code is executed.
- The audit log is append-only at the SQLite trigger level.
- The initial API does not yet include end-user authentication or authorization. Do not expose it to the public internet until authentication, rate limiting, request-size limits and deployment hardening are implemented.
- Production deployment must use HTTPS and a restricted network boundary.
