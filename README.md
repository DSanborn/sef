# Software Engineering Foundation

SEF is a reusable engineering template for AI projects and other software. It connects each acceptance criterion to the code, checks and evidence that support it. A developer can trace a requirement to a published interface, run a named check, inspect its output and see when a later change invalidates the result. The baseline runs offline on Linux with Python 3.11+ and Git. External tools are selected by project profile.

## First run

From this checkout, add its launcher to your current shell. Choose a new project path.

```sh
export PATH="$PWD/bin:$PATH"
sef --version
sef init ../example-product --dry-run
sef init ../example-product
cd ../example-product
sef validate
sef verify --run
sef gates
sef trace AC-FORMAT
sef report --format markdown
```

The new project contains a small versioned JSON producer and a separate consumer that checks its delivered bytes. Its single passing criterion qualifies that example. For an existing product, use `adopt` and map the first criterion to actual product code. [Adoption and migration](docs/adoption.md)

| Objective | Entry point |
|---|---|
| Check adopted tools, configuration and drift | `sef doctor`, `sef validate` |
| Find upstream requirements and downstream cases | `sef trace REQ-FORMAT`, `sef impact .sef/engineering/produce.py` |
| Collect evidence or inspect existing coverage | `sef verify --run`, `sef verify` |
| Run the adopted gates or assess maturity | `sef gates`, `sef audit` |
| Preview issue changes and hierarchy | `sef sync`, `sef relations`, `sef bootstrap` |
| Review and migrate a baseline | `sef upgrade --dry-run`, `sef rollback --dry-run` |
| Hand off work against a stable requirement | `sef cycle --help`, `sef report` |

## Maintain the foundation

```sh
make check demo
bin/sef verify --run
bin/sef gates
bin/sef report --format markdown
```

The checkout has its own requirements and tests. Each shipped behavioral claim links to a test group. `make demo` exercises both kinds of adoption and preserves the original files of its disposable product. [Release assessment](quality/release-assessment.md) · [Changelog](CHANGELOG.md)

## Engineering reference

- [Architecture and data ownership](docs/architecture.md) and [requirements contract](requirements/guide.md)
- [Engineering lifecycle](governance/lifecycle.md), [assessment method](docs/assessment.md) and [verification design](verification/test-design.md)
- [YouTrack and MCP](integrations/youtrack/guide.md), [agent collaboration](docs/agents.md) and [external evaluation reports](integrations/external_reports/README.md)
- [Profiles and CI](docs/profiles-ci.md), [infrastructure operations](infrastructure/operations.md) and [security controls](security/controls.md)
- [Record and verify the source inputs for an evaluation](provenance/README.md)
