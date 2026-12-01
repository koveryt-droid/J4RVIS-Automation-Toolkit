# J4RVIS Automation Toolkit

An early-stage, open-source command-line toolkit for self-hosted Windows environments and resource-constrained systems. It is a standalone project and does not contain any private J4RVIS infrastructure or credentials.

## Current features

- CPU, memory and system disk usage as JSON.
- HTTP(S) endpoint health checks.
- Windows service status inspection.
- Explicitly allowlisted service recovery; dry-run unless `--apply` is passed.
- Local ZIP backups of explicitly selected directories (links and reparse points skipped).
- Optional local Ollama text generation; model output is never executed as code.

## Installation

Requires Python 3.10+ and Windows for service operations. Other commands can also run on Linux. No paid API is required. Install a local model through Ollama separately if needed.

```powershell
python -m pip install -r requirements.txt
python toolkit.py status
python toolkit.py health http://localhost:8080/health
python toolkit.py service ExampleService
python toolkit.py recover ExampleService --allow ExampleService
python toolkit.py backup C:\ExampleData D:\ExampleBackups
python toolkit.py ask --model YOUR_INSTALLED_MODEL "Suggest a health check"
```

Replace example values with your own. The recovery command only requests a start for a stopped service. To actually start it, add `--apply` after reviewing the dry-run. Windows permissions still apply. The allowlist is a CLI safety guard, not an authorization boundary. Do not expose this CLI as a public remote execution service. A successful start request does not guarantee service health.

Backups are unencrypted ZIP archives, not application-consistent snapshots. Use a protected destination, quiesce applications before backing up live data, and verify restoration separately. Avoid archiving secrets or files you do not have permission to access. The toolkit has no automatic scheduler, web UI, or agent orchestration engine yet.

## Tests

```powershell
python -m unittest discover -s tests -v
```

The tests cover core behavior and mock service and AI integration. Real Windows service recovery and a live Ollama instance need separate local validation.

## Roadmap

- Scheduled health checks and structured execution logs.
- Declarative automation workflows and configuration validation.
- Restricted tool adapters for local AI agents.
- More integration tests on Windows and improved backup verification.

## Contributing

Bug reports, reproducible examples and small pull requests are welcome. Never include credentials, private endpoints or personal information in issues or pull requests. Please include your operating system, Python version and steps to reproduce.

## License

MIT. See LICENSE in the repository.
