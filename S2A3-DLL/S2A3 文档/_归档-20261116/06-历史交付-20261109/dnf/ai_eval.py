"""dnf.ai_eval - evaluator for the AI decision scripts.

Implements the predicate semantics documented in docs/formats/ai.md so the
grammar can be validated by execution, not just by parsing.

The world is abstract: implement `World` to provide the queries the predicates
need.  `MockWorld` returns deterministic values and records which predicates a
script actually uses.
"""
from __future__ import annotations
from dataclasses import dataclass, field


@dataclass
class Result:
    kind: str                 # slot | action | import | none | unknown
    value: object = None
    trace: list = field(default_factory=list)


UNKNOWN = object()


class World:
    """Interface a caller must satisfy."""

    def value(self, source: str):
        """Numeric value for a value source such as hp / mp / my level."""
        raise NotImplementedError(source)

    def skill_cooltime(self, slot: int) -> bool:
        """True when the skill is still cooling down."""
        raise NotImplementedError

    def skill_usable(self, slot: int) -> bool:
        raise NotImplementedError

    def target_in_area(self, x, y, w, h) -> bool:
        raise NotImplementedError

    def count_in_area(self, x, y, w, h, enemy_only=False) -> int:
        raise NotImplementedError

    def attack_enable(self) -> bool:
        raise NotImplementedError

    def query(self, name: str, args: list) -> bool:
        """A source used directly as a predicate: [hit] 1, [target state] 4.0 ...

        These are parameterised queries rather than comparisons; the engine
        answers them directly.
        """
        raise NotImplementedError(name)

    def set_var(self, name: str, args: list) -> None:
        """A `[set <name>] args` directive mutates AI state."""
        raise NotImplementedError(name)

    def rand(self, lo, hi) -> float:
        raise NotImplementedError

    def last(self):
        raise NotImplementedError

    def set_last(self, v) -> None:
        raise NotImplementedError


class MockWorld(World):
    """Deterministic world: everything false / zero, random returns midpoint."""

    def __init__(self, seed: int = 0):
        self.seed = seed
        self._last = 0.0
        self.used = set()

    def value(self, source):
        self.used.add(source)
        return 0.0

    def skill_cooltime(self, slot):
        self.used.add("skill_cooldown")
        return False

    def skill_usable(self, slot):
        self.used.add("skill_usable")
        return False

    def target_in_area(self, x, y, w, h):
        self.used.add("target_in_area")
        return False

    def count_in_area(self, x, y, w, h, enemy_only=False):
        self.used.add("count_in_area")
        return 0

    def query(self, name, args):
        self.used.add("query:" + name)
        return False

    def set_var(self, name, args):
        self.used.add("set:" + name)

    def attack_enable(self):
        self.used.add("attack_enable")
        return True

    def rand(self, lo, hi):
        self.used.add("random")
        return (lo + hi) / 2.0

    def last(self):
        return self._last

    def set_last(self, v):
        self._last = v


_OPS = {
    "==": lambda a, b: a == b,
    "!=": lambda a, b: a != b,
    "<": lambda a, b: a < b,
    ">": lambda a, b: a > b,
    "<=": lambda a, b: a <= b,
    ">=": lambda a, b: a >= b,
}


def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return x


def _eval_cond(node, w: World):
    """Return (bool | None, value) for one condition node."""
    src, pred, args = node.source, node.pred, [a for a in node.args if a != "<chain>"]

    if node.source == "void" and not pred:
        return None, None

    # predicates that carry their own meaning
    if pred == "is the skill in cooltime()":
        return w.skill_cooltime(int(float(args[0]))), None
    if pred == "is target in attack area()":
        return w.target_in_area(*[float(a) for a in args[:4]]), None
    if pred == "is target in attack area_box()":
        return w.target_in_area(*[float(a) for a in args[:4]]), None
    if pred == "is target in attack area_surround()":
        return w.target_in_area(*[float(a) for a in args[:4]]), None
    if pred == "is target object in area()":
        return w.target_in_area(*[float(a) for a in args[:4]]), None
    if pred == "number of in attack area()":
        return w.count_in_area(*[float(a) for a in args[:4]]) > 0, None
    if pred == "enemy number of in attack area()":
        return w.count_in_area(*[float(a) for a in args[:4]], enemy_only=True) > 0, None
    if pred == "is attack action enable()":
        return w.attack_enable(), None
    if pred == "get random()":
        v = w.rand(float(args[0]), float(args[1]))
        w.set_last(v)
        return True, v
    if pred == "check random()":
        v = w.rand(0.0, 100.0)
        w.set_last(v)
        return True, v
    if pred == "is in range()":
        base = w.value(src)
        if len(args) >= 2:
            return (float(args[0]) <= base <= float(args[1])), None
        return None, None

    # comparison operators: compare the value source against a constant
    op = None
    pct = False
    if pred.startswith("%"):
        pct = True
        op = pred[1:].strip() or ">="      # bare `%` is read as a threshold
    elif pred in _OPS:
        op = pred
    if op in _OPS:
        base = w.last() if src == "last result" else w.value(src)
        rhs = _num(args[0]) if args else 0.0
        if not isinstance(base, (int, float)):
            return None, None
        return bool(_OPS[op](base, rhs)), None

    if pred == "":
        # No backtick predicate: the source *is* the query, its args are params.
        if src.startswith("set "):
            w.set_var(src[4:].strip(), args)
            return True, None
        if src.startswith("check use skill"):
            return w.skill_usable(int(float(args[0]))), None
        if src and src != "void":
            return w.query(src, args), None
        return None, None

    # A backtick that is not an operator is a *string argument* to the source,
    # e.g. [think] [check party buff on] `priest`
    #      [think] [target state] `4.0`
    if src and src != "void":
        return w.query(src, [pred] + args), None

    return None, None      # unimplemented predicate


def evaluate(nodes, w: World, depth: int = 0) -> Result:
    if depth > 64:
        return Result("unknown", "depth")
    for nd in nodes:
        if nd.kind == "return":
            return Result("slot", nd.value)
        if nd.kind == "return_str":
            return Result("action", nd.value)
        if nd.kind == "other":
            if nd.value == "import ai":
                name = " ".join(nd.args).strip().strip("`")
                return Result("import", name)
            continue
        if nd.kind == "cond":
            ok, _ = _eval_cond(nd, w)
            if ok is None:
                return Result("unknown", f"{nd.source}|{nd.pred}")
            branch = nd.then if ok else nd.other
            if branch:
                r = evaluate(branch, w, depth + 1)
                if r.kind != "none":
                    return r
            # no branch taken -> keep scanning siblings
    return Result("none", None)
