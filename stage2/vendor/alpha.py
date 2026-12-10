"""Independent comparison of raw Lean expressions, without normalization or hashes."""


def equivalent(left: dict, right: dict) -> bool:
    locals_forward, locals_reverse = {}, {}
    universes_forward, universes_reverse = {}, {}
    compared_local_types = set()

    def match_name(a, b, forward, reverse):
        if a in forward:
            return forward[a] == b
        if b in reverse:
            return False
        forward[a], reverse[b] = b, a
        return True

    def compare(a, b):
        if not isinstance(a, list) or not isinstance(b, list) or not a or not b:
            return a == b
        if a[0] != b[0] or len(a) != len(b):
            return False
        tag = a[0]
        if tag == "mvar":
            raise ValueError("cannot validate an unresolved metavariable")
        if tag == "fvar":
            x, y = a[1], b[1]
            if not match_name(x, y, locals_forward, locals_reverse):
                return False
            if (x, y) not in compared_local_types:
                compared_local_types.add((x, y))
                return compare(left["local_types"][x], right["local_types"][y]) and compare(
                    left.get("local_values", {}).get(x), right.get("local_values", {}).get(y)
                )
            return True
        if tag == "param":
            return match_name(a[1], b[1], universes_forward, universes_reverse)
        if tag in {"forall", "lam", "let"}:
            # Named binder fields do not affect the de Bruijn-bound bodies.
            return all(compare(x, y) for x, y in zip(a[2:], b[2:], strict=True))
        if tag == "const":
            return (
                a[1] == b[1]
                and len(a[2]) == len(b[2])
                and all(compare(x, y) for x, y in zip(a[2], b[2], strict=True))
            )
        return all(compare(x, y) for x, y in zip(a[1:], b[1:], strict=True))

    return compare(left["body"], right["body"])
