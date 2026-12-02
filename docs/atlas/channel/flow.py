"""Currents along the wires (or tracks) of one net from the currents at its pins.

Nodes are points, edges are wire pieces with a conductance (1 / length). Pins draw current out of the
net; hub edges tie points that continue elsewhere (labels, power symbols, vias to planes) to one
virtual node, which balances the net. For a tree the result is exact (Kirchhoff); for loops it is the
split of a resistive network, which is how the copper would share the current.
"""
import numpy as np

class Net:
    def __init__(self):
        self.ix = {}; self.edges = []          # (a, b, g, payload)
    def node(self, key):
        if key not in self.ix: self.ix[key] = len(self.ix)
        return self.ix[key]
    def edge(self, a, b, g, payload=None):
        ia, ib = self.node(a), self.node(b)
        if ia != ib: self.edges.append((ia, ib, g, payload))
    def solve(self, sinks, ref=None, frames=None):
        """sinks: {node key: [current drawn out of the net at each frame]} -> [(payload, [current a->b per frame])]"""
        n = len(self.ix)
        if n < 2 or not self.edges: return []
        F = frames or (len(next(iter(sinks.values()))) if sinks else 1)
        L = np.zeros((n, n))
        for a, b, g, _ in self.edges:
            L[a, a] += g; L[b, b] += g; L[a, b] -= g; L[b, a] -= g
        B = np.zeros((n, F))
        for k, s in sinks.items():
            if k in self.ix: B[self.ix[k]] -= np.asarray(s)
        # connected components: each needs a reference node (the hub if present)
        comp = [-1] * n; adj = [[] for _ in range(n)]
        for a, b, *_ in self.edges: adj[a].append(b); adj[b].append(a)
        c = 0
        for s in range(n):
            if comp[s] >= 0: continue
            st = [s]; comp[s] = c
            while st:
                u = st.pop()
                for v in adj[u]:
                    if comp[v] < 0: comp[v] = c; st.append(v)
            c += 1
        refs = []
        for k in range(c):
            members = [i for i in range(n) if comp[i] == k]
            r = self.ix[ref] if ref in self.ix and comp[self.ix[ref]] == k else members[0]
            refs.append(r)
        keep = [i for i in range(n) if i not in refs]
        P = np.zeros((n, F))
        if keep:
            P[keep] = np.linalg.solve(L[np.ix_(keep, keep)] + 1e-15 * np.eye(len(keep)), B[keep])
        return [(pl, ((P[a] - P[b]) * g).tolist()) for a, b, g, pl in self.edges if pl is not None]
