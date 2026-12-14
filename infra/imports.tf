# The repository already exists (it is where this code lives), so the first
# apply adopts it into the state instead of creating it. Once applied, this
# block does nothing and can stay. The two rulesets have no import: the first
# apply creates them. If the repository already has a ruleset, import it too,
# with the id from the address of its page under Settings, Rules:
#
#   import {
#     to = github_repository_ruleset.main
#     id = "<repository>:<ruleset id>"
#   }
import {
  to = github_repository.this
  id = local.repository
}
