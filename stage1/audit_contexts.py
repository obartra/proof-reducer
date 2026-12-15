"""Keep independent compiled module environments separate during identity audits.

The compiled index is used only to propose non-conflicting import groups. Lean
still imports and replays every group, checks actual owners and certifies Prop.
No declaration collision is accepted by this planner.
"""

def plan_contexts(rows, requested, owners):
    by_module = {row['module']: row for row in rows}
    if len(by_module) != len(rows):
        raise ValueError('duplicate compiled audit module')
    requested = set(requested)
    if not requested <= by_module.keys() or not set(owners.values()) <= requested:
        raise ValueError('audit context lacks compiled module metadata')
    memo = {}
    def closure(module, visiting=frozenset()):
        if module in memo:
            return memo[module]
        if module in visiting:
            raise ValueError('cyclic compiled module imports')
        result = {module}
        for dependency in by_module[module]['imports']:
            if dependency in by_module:
                result.update(closure(dependency, visiting | {module}))
        memo[module] = result
        return result
    def declarations(modules):
        result = {}
        for module in sorted(modules):
            for row in by_module[module]['declarations']:
                key = tuple(row['key'])
                owner = row['canonical_module']
                if key in result and result[key] != owner:
                    return None
                result[key] = owner
        return result
    groups = []
    # Start with the target environments. A challenge with the same public names
    # cannot determine which declaration represents a solution target.
    order = sorted(set(owners.values())) + sorted(requested - set(owners.values()))
    for module in order:
        cone = closure(module)
        if declarations(cone) is None:
            raise ValueError('compiled module context is internally ambiguous: ' + module)
        for group in groups:
            if declarations(group['closure'] | cone) is not None:
                group['modules'].add(module)
                group['closure'].update(cone)
                break
        else:
            groups.append({'modules': {module}, 'closure': set(cone)})
    for group in groups:
        group['targets'] = sorted(name for name, owner in owners.items()
                                  if owner in group['modules'])
        group['modules'] = sorted(group['modules'])
        group['closure'] = sorted(group['closure'])
    if {m for g in groups for m in g['modules']} != requested:
        raise ValueError('audit import context coverage differs')
    if sorted(t for g in groups for t in g['targets']) != sorted(owners):
        raise ValueError('audit target context coverage differs')
    return groups
