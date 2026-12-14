# Miyagi

[![CI](https://github.com/gotofritz/miyagi/actions/workflows/ci.yml/badge.svg)](https://github.com/gotofritz/miyagi/actions/workflows/ci.yml)
[![Coverage](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/gotofritz/miyagi/badges/coverage.json)](https://github.com/gotofritz/miyagi/actions/workflows/ci.yml)
[![License: 0BSD](https://img.shields.io/badge/license-0BSD-green.svg)](LICENSE.md)

A personal organiser of programming katas

---

## Why

With so much happening in the tech landscape, engineers often find themselves focusing on certain tech areas because of project requirements, and neglecting others. Katas is an attempt at keeping skills across the board fresh by regularly practicing focused short tasks across many areas.

---

## Development

Needs [uv](https://docs.astral.sh/uv/); Python 3.14 comes through it.

```bash
make install   # dependencies from uv.lock, and the pre-commit hooks
make help      # every target
make qa        # lint, type check, tests with coverage: what CI runs
```

Releases: `make release` starts a release branch with the next version and its
`CHANGELOG.md` section; CI tags `v<version>` when its PR merges.

## Repository settings

The GitHub settings (squash merges only, the `main` ruleset and its required
checks, secret scanning) are Terraform in `infra/`. Copy `.env_template` to
`.env`, put a token with admin rights on the repository in it, then:

```bash
source .env
terraform -chdir=infra init
terraform -chdir=infra import github_repository.miyagi miyagi   # once
make infra
```

---

## License

[0BSD](LICENSE.md) — do whatever you like with it.
