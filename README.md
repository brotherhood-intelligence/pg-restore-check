# pg-restore-check

Verify that a local PostgreSQL backup actually restores. The check loads a plain SQL file into a fresh PostgreSQL 17 container, stops on the first SQL error, and reports the restore and cleanup outcomes.

## Quickstart

Install Python 3.10 or later and start Docker. The first run pulls the PostgreSQL 17 image if needed.

```sh
git clone https://github.com/brotherhood-intelligence/pg-restore-check.git
cd pg-restore-check
python pg_restore_check.py examples/pass.sql
python pg_restore_check.py examples/fail.sql
```

The first example exits with status 0. The second demonstrates a duplicate-key error and exits with status 1. Both should report successful cleanup. Status 2 indicates invalid input or a missing Docker CLI.

To check your own trusted plain SQL dump, replace the example path with its local path. The container has no network and publishes no ports. The CLI streams the file through standard input and removes the container and its anonymous volume when finished. PostgreSQL can print SQL error details to standard error, so treat the output as sensitive when working with real backups.

This check covers SQL restore and cleanup. Custom-format dumps, external object storage, platform secrets, application compatibility checks, and backups requiring extensions unavailable in the stock PostgreSQL 17 image are outside this release.

See [Contributing](CONTRIBUTING.md) and [Security](SECURITY.md).
