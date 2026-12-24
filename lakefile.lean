import Lake
open Lake DSL

package prometheusFormal where
  version := v!"0.1.0"
  defaultTargets := #[`PrometheusFormal]

require mathlib from git
  "https://github.com/leanprover-community/mathlib4" @ "v4.24.0"

lean_lib PrometheusFormal
