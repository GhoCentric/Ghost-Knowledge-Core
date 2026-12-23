"""Host-owned communication policy, used identically with both backends."""
class Policy:
    def __init__(self, factions, bridges):
        self.factions = dict(factions)
        self.bridges = set(bridges)

    def set_bridge(self, speaker, listener, enabled):
        if enabled:
            self.bridges.add((speaker, listener))
        else:
            self.bridges.discard((speaker, listener))

    def permits(self, speaker, listener):
        return (self.factions[speaker] == self.factions[listener]
                or (speaker, listener) in self.bridges)
