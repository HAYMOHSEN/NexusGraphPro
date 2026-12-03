"""Knowledge map: documents linked through the concepts they share, with a force layout."""
from __future__ import annotations

import math
from collections import Counter, defaultdict
from typing import Dict, List, Sequence, Tuple

import numpy as np

from .database import LibraryDB
from .models import GraphEdge, GraphNode

MAX_DOCUMENTS = 80


def build_graph(db: LibraryDB, max_concepts: int = 40) -> Tuple[List[GraphNode], List[GraphEdge]]:
    rows = db.doc_concepts()
    if not rows:
        return [], []
    docs: Dict[int, Tuple[str, str]] = {}
    concept_docs: Dict[str, Dict[int, int]] = defaultdict(dict)
    labels: Dict[str, Counter] = defaultdict(Counter)
    for doc_id, name, path, key, label, freq in rows:
        docs[doc_id] = (name, path)
        concept_docs[key][doc_id] = concept_docs[key].get(doc_id, 0) + int(freq)
        labels[key][label] += int(freq)

    n_docs = len(docs)
    # Concepts shared by several documents first; when the library is small, fill with
    # each document's strongest concepts so the map is never empty.
    shared = [(k, d) for k, d in concept_docs.items() if len(d) >= 2]
    shared.sort(key=lambda kv: (len(kv[1]), sum(kv[1].values())), reverse=True)
    chosen = shared[:max_concepts]
    if len(chosen) < max(6, max_concepts // 3):
        singles = [(k, d) for k, d in concept_docs.items() if len(d) == 1]
        singles.sort(key=lambda kv: sum(kv[1].values()), reverse=True)
        chosen += singles[: max(0, min(max_concepts, 12) - len(chosen))]

    linked_docs: Counter = Counter()
    for _k, dmap in chosen:
        for d in dmap:
            linked_docs[d] += 1
    doc_ids = [d for d, _ in linked_docs.most_common(MAX_DOCUMENTS)]
    for d in docs:
        if len(doc_ids) >= min(MAX_DOCUMENTS, n_docs):
            break
        if d not in doc_ids:
            doc_ids.append(d)
    doc_set = set(doc_ids)

    nodes: List[GraphNode] = []
    edges: List[GraphEdge] = []
    for d in doc_ids:
        name, path = docs[d]
        nodes.append(GraphNode(node_id=f"doc:{d}", label=name, node_type="document", weight=linked_docs.get(d, 0),
                               path=path))
    for key, dmap in chosen:
        present = {d: f for d, f in dmap.items() if d in doc_set}
        if not present:
            continue
        nodes.append(GraphNode(node_id=f"concept:{key}", label=labels[key].most_common(1)[0][0], node_type="concept",
                               weight=len(present), meta=key))
        for d, f in present.items():
            edges.append(GraphEdge(source=f"doc:{d}", target=f"concept:{key}", weight=float(f)))
    layout(nodes, edges)
    return nodes, edges


def layout(nodes: Sequence[GraphNode], edges: Sequence[GraphEdge], iterations: int = 300, seed: int = 7,
           spacing: float = 78.0) -> None:
    """Force-directed layout (Fruchterman–Reingold with gravity), deterministic.

    Gravity keeps disconnected documents close to the main cluster, and the result is
    scaled so that neighbouring nodes sit about ``spacing`` pixels apart.
    """
    n = len(nodes)
    if n == 0:
        return
    if n == 1:
        nodes[0].x = nodes[0].y = 0.0
        return
    index = {nd.node_id: i for i, nd in enumerate(nodes)}
    rng = np.random.default_rng(seed)
    pos = np.zeros((n, 2))
    docs = [i for i, nd in enumerate(nodes) if nd.node_type == "document"]
    cons = [i for i, nd in enumerate(nodes) if nd.node_type != "document"]
    spread = math.sqrt(n)
    for group, radius in ((docs, spread), (cons, spread * 0.5)):
        for j, i in enumerate(group):
            ang = 2 * math.pi * j / max(1, len(group))
            pos[i] = (radius * math.cos(ang), radius * math.sin(ang))
    pos += rng.normal(scale=0.05, size=pos.shape)
    mass = np.array([2.0 if nd.node_type == "document" else 1.0 for nd in nodes])

    e_idx = np.array([(index[e.source], index[e.target]) for e in edges if e.source in index and e.target in index],
                     dtype=int).reshape(-1, 2)
    k = 1.0
    temp = spread * 0.25
    for _ in range(iterations):
        delta = pos[:, None, :] - pos[None, :, :]
        dist = np.linalg.norm(delta, axis=-1)
        np.fill_diagonal(dist, 1.0)
        dist = np.maximum(dist, 0.05)
        strength = (k * k * mass[:, None] * mass[None, :]) / (dist * dist)
        np.fill_diagonal(strength, 0.0)
        disp = (strength[:, :, None] * delta).sum(axis=1)
        if len(e_idx):
            d = pos[e_idx[:, 0]] - pos[e_idx[:, 1]]
            dl = np.maximum(np.linalg.norm(d, axis=1), 0.05)
            att = (dl / k)[:, None] * d
            np.subtract.at(disp, e_idx[:, 0], att)
            np.add.at(disp, e_idx[:, 1], att)
        disp -= (0.35 * mass)[:, None] * pos  # gravity grows with distance: no stray islands
        length = np.maximum(np.linalg.norm(disp, axis=1), 1e-9)
        pos += disp / length[:, None] * np.minimum(length, temp)[:, None]
        temp = max(0.01, temp * 0.982)
    pos -= pos.mean(axis=0)
    # scale by typical nearest-neighbour distance so nodes never pile up
    delta = pos[:, None, :] - pos[None, :, :]
    dist = np.linalg.norm(delta, axis=-1)
    np.fill_diagonal(dist, np.inf)
    nn = np.median(dist.min(axis=1)) or 1.0
    pos = pos / nn * spacing
    # nodes without links: park them on a ring just outside the connected cluster
    degree = np.zeros(n, dtype=int)
    if len(e_idx):
        np.add.at(degree, e_idx[:, 0], 1)
        np.add.at(degree, e_idx[:, 1], 1)
    lonely = [i for i in range(n) if degree[i] == 0]
    linked = [i for i in range(n) if degree[i] > 0]
    if lonely and linked:
        center = pos[linked].mean(axis=0)
        ring = np.linalg.norm(pos[linked] - center, axis=1).max() + spacing * 1.4
        for j, i in enumerate(lonely):
            ang = -math.pi / 2 + 2 * math.pi * j / max(len(lonely), 8)
            pos[i] = center + ring * np.array([math.cos(ang), math.sin(ang)])
    for i, nd in enumerate(nodes):
        nd.x, nd.y = float(pos[i, 0]), float(pos[i, 1])
