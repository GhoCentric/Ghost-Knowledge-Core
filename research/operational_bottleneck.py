"""Research-only read coalescing and attribution around the frozen host workload."""
from collections import OrderedDict, defaultdict
from time import perf_counter_ns
from research.operational_gameplay import run, timing

CACHE_CAPACITY = 2
CATEGORIES = ("fact", "build_observe", "observe", "correction", "report", "retry", "relay",
              "view_build", "view_reuse", "has", "snapshot", "restore")


class Probe:
    def __init__(self):
        self.samples = defaultdict(list)
        self.started = False
        self.max_cache_entries = 0
        self.max_cached_items = 0

    def call(self, category, fn, *args, **kwargs):
        start = perf_counter_ns()
        result = fn(*args, **kwargs)
        self.samples[category].append(perf_counter_ns()-start)
        return result

    def cache_size(self, cache):
        self.max_cache_entries = max(self.max_cache_entries, len(cache))
        self.max_cached_items = max(self.max_cached_items, sum(len(v.items) for v in cache.values()))

    def report(self):
        return {
            "operations": {k: {"count": len(v), "total_ns": sum(v),
                               **timing(v, 1_000_000), "samples_ns": v}
                           for k, v in sorted(self.samples.items())},
            "max_cache_entries": self.max_cache_entries,
            "max_cached_items": self.max_cached_items,
        }


class ReadOnlyWorkloadView:
    """Internal adapter for the frozen harness, whose callers only read items."""
    def __init__(self, view, probe):
        self.items = view.items
        self._view = view
        self._probe = probe

    def has(self, *args, **kwargs):
        return self._probe.call("has", self._view.has, *args, **kwargs)


def instrument(world_class, probe, reuse):
    """Explicitly restricted to the frozen workload API and single-thread ownership.

    Cached views must never be exposed to mutable consumers. All successful writes
    through this adapter invalidate the destination actor (even exact retries).
    Restore creates a new empty cache. View shapes are keyed independently.
    """
    class Instrumented:
        def __init__(self, world=None):
            self.world = world_class() if world is None else world
            self.cache = OrderedDict()
            self.last_report = None

        def invalidate(self, actor):
            self.cache.pop((actor, True), None)
            self.cache.pop((actor, False), None)

        def fact(self, *args, **kwargs):
            result = probe.call("fact", self.world.fact, *args, **kwargs)
            self.cache.clear()
            return result

        def observe(self, actor, *args, **kwargs):
            if not probe.started:
                category = "build_observe"
            else:
                category = "correction" if "supersedes" in kwargs or "supersedes_fields" in kwargs else "observe"
            result = probe.call(category, self.world.observe, actor, *args, **kwargs)
            self.invalidate(actor)
            self.last_report = None
            return result

        def report(self, speaker, listener, source_id, **kwargs):
            # Labels describe the frozen workload's exact call pattern, not engine semantics.
            key = (speaker, listener, source_id)
            if "details" in kwargs:
                category = "relay"
            elif key == self.last_report:
                category = "retry"
            else:
                category = "report"
            result = probe.call(category, self.world.report, speaker, listener, source_id, **kwargs)
            self.invalidate(listener)
            self.last_report = key
            return result

        def view(self, actor, *, current_only):
            key = (actor, current_only)
            if reuse and key in self.cache:
                view = probe.call("view_reuse", self.cache.pop, key)
                self.cache[key] = view
            else:
                view = probe.call("view_build", self.world.view, actor, current_only=current_only)
                if reuse:
                    self.cache[key] = view
                    if len(self.cache) > CACHE_CAPACITY:
                        self.cache.popitem(last=False)
                    probe.cache_size(self.cache)
            return ReadOnlyWorkloadView(view, probe)

        def snapshot(self):
            probe.started = True
            return probe.call("snapshot", self.world.snapshot)

        @classmethod
        def restore(cls, snapshot):
            return cls(probe.call("restore", world_class.restore, snapshot))

    return Instrumented


def measured_run(world_class, profile, reuse, *, memory=False):
    probe = Probe()
    out = run(instrument(world_class, probe, reuse), profile, memory=memory)
    out["attribution"] = probe.report()
    return out
