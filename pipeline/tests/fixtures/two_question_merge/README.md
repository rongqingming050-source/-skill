# Two-question merge fixture

The acceptance test preprocesses the same handoff draft as `q1` and `q2`, then
applies only fixture-local YAML mutations. The mutations deliberately create
both mergeable and conflicting semantic records, including compatible and
incompatible output/input interfaces. The fixture is not a model or result
source and must not be used to alter production business facts.
