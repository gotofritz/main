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

The GitHub settings are Terraform in `infra/`: squash merges only, branches
deleted once merged, secret scanning and push protection, a `main` that changes
only through a pull request whose `make qa` and `Conventional Commit title`
checks pass, and no `claude/…` branches. Change a setting there, not on GitHub.

The state lives in [HCP Terraform](https://app.terraform.io), in a workspace
whose execution mode is **Local**: HCP only stores the state, and the GitHub
runner (or your machine) does the work. The `Terraform` workflow
(`.github/workflows/terraform.yml`) plans every pull request that touches
`infra/`, with the plan in the run summary, and applies on the merge to `main`.
Nothing else applies it.

The workflow needs these, under the repository's Settings, Secrets and
variables, Actions:

| Name | Kind | What |
| --- | --- | --- |
| `TF_CLOUD_ORGANIZATION` | variable | your HCP Terraform organization |
| `TF_WORKSPACE` | variable | this repository's workspace in it |
| `TF_API_TOKEN` | secret | an HCP Terraform user or team token |
| `TF_GITHUB_TOKEN` | secret | a fine-grained GitHub token for this repository only, with *Administration: read and write*; the built-in `GITHUB_TOKEN` cannot change settings or rulesets |

The GitHub token expires: put its date in a reminder.

To plan from your machine against the same state, copy `.env_template` to
`.env` (gitignored), fill it in, then:

```bash
source .env
terraform login   # once, for HCP Terraform
make infra        # shows the plan, applies only on yes
```

## Using this repository as a template

miyagi is the starting point for new projects. GitHub's *Use this template*
copies the files only: settings, secrets and variables are set up again for
each new repository.

1. **Create the repository** from this one with *Use this template* (it is
   marked a template by `is_template` in `infra/repository.tf`).
2. **Rename** everything called miyagi, on a branch (`chore-setup`, say). `git
   grep -n miyagi` lists them:
   - `pyproject.toml`: `name`, `description`; keep `version = "0.1.0"`, and
     delete `CHANGELOG.md` if the template had one
   - `src/miyagi/` to `src/<package>/`, and the import in
     `tests/test_package.py`
   - `README.md`: title, badges, the blurb; `SECURITY.md`: the link
   - `infra/repository.tf`: the `locals` at the top, with `is_template = false`
   - then `uv lock`
3. **HCP Terraform**: in your organization, create a workspace for the
   repository (*CLI-driven workflow*), and under its Settings, General, set
   *Execution mode* to **Local**. The `TF_API_TOKEN` of another repository can
   be reused.
4. **Repository variables and secrets**: the four in the table above, from
   the GitHub web page or with `gh`:

   ```bash
   gh variable set TF_CLOUD_ORGANIZATION --body <organization>
   gh variable set TF_WORKSPACE --body <workspace>
   gh secret set TF_API_TOKEN
   gh secret set TF_GITHUB_TOKEN
   ```

5. **Open the pull request** for the branch of step 2. It touches `infra/`, so
   the `Terraform` workflow plans it: the plan should import the repository
   (`infra/imports.tf`), create the `protect-main` and `blocked branches`
   rulesets, and move the merge settings to squash only. Anything else is a
   setting that differs from the Terraform.
6. **Merge it.** The merge applies the plan. From then on nothing, the owner
   included, pushes to `main` directly: every change goes through a pull
   request whose checks pass.
7. **Locally**: `make install`, then `make qa`.
8. **By hand on GitHub**, which the Terraform does not cover: turn on
   *Private vulnerability reporting* (`SECURITY.md` points to it) and
   Dependabot alerts, under Settings, Advanced Security.

The coverage badge needs nothing: the first CI run on `main` creates the
`badges` branch it reads.

---

## License

[0BSD](LICENSE.md) — do whatever you like with it.
