"""Estimate a road path on a local WGS84 Geofabrik roads layer. For illustration only."""

import math
from collections import defaultdict
from heapq import heappop, heappush
from itertools import pairwise

import numpy as np

from geometry import require
from locations import distance_km, valid_gps


# Relative costs favour main roads. They are not speed or journey time estimates.
COST = {
    "motorway": 1,
    "trunk": 1.1,
    "primary": 1.2,
    "secondary": 1.5,
    "tertiary": 1.9,
    "unclassified": 2.4,
    "residential": 3.5,
    "service": 5,
    "living_street": 7,
    "road": 3,
}


def road_lines(path, bounds):
    try:
        import shapefile
    except ImportError as exc:
        raise ValueError("Reading local SHP files requires pyshp >= 3") from exc
    require(
        path.is_file() and path.suffix.lower() == ".shp", "Expected a local .shp file"
    )
    with shapefile.Reader(str(path)) as layer:
        for record in layer.iterShapeRecords(fields=["fclass", "oneway"], bbox=bounds):
            kind, direction = record.record.fclass, record.record.oneway
            weight = COST.get(kind, 3 if kind.endswith("_link") else None)
            if not weight:
                continue
            require(direction in {"B", "F", "T"}, "Unsupported one-way coding")
            shape = record.shape
            for start, end in pairwise([*shape.parts, len(shape.points)]):
                yield shape.points[start:end], weight, direction


def distance(a, b):
    return distance_km(a[1], a[0], b[1], b[0])


def network(lines):
    graph = defaultdict(list)
    for points, weight, direction in lines:
        for a, b in pairwise(map(tuple, points)):
            if a == b:
                continue
            cost = distance(a, b) * weight
            if direction != "T":
                graph[a].append((b, cost))
            if direction != "F":
                graph[b].append((a, cost))
            graph.setdefault(b, [])
            graph.setdefault(a, [])
    require(graph, "No usable roads in this area")
    return graph


def path_between(graph, start, end):
    queue = [(0, start)]
    costs = {start: 0}
    prev = {}
    while queue:
        cost, a = heappop(queue)
        if a == end:
            points = [a]
            while points[-1] != start:
                points.append(prev[points[-1]])
            return points[::-1]
        if cost > costs[a]:
            continue
        for b, edge in graph[a]:
            if cost + edge < costs.get(b, math.inf):
                costs[b] = cost + edge
                prev[b] = a
                heappush(queue, (cost + edge, b))
    raise ValueError(
        "Disconnected road leg. Check stops, map extent and transport mode"
    )


class Roads:
    def __init__(self, lines):
        self.graph = network(lines)
        self.nodes = list(self.graph)
        self.x, self.y = np.array(self.nodes).T
        require(
            np.max(abs(self.x)) <= 180 and np.max(abs(self.y)) <= 90,
            "Expected WGS84 longitude / latitude",
        )

    def snap(self, point, limit):
        lon, lat = point
        require(valid_gps(lat, lon), "Invalid road stop")
        delta = ((self.x - lon) * math.cos(math.radians(lat))) ** 2 + (
            self.y - lat
        ) ** 2
        node = self.nodes[int(delta.argmin())]
        gap = distance(point, node)
        require(
            gap <= limit, f"Closest road vertex is {gap:.2f} km away. Check the stop"
        )
        return node

    def route(self, points, limit):
        nodes = [self.snap(p, limit) for p in points]
        line = [nodes[0]]
        for a, b in pairwise(nodes):
            line.extend(path_between(self.graph, a, b)[1:])
        require(len(line) > 1, "All road stops collapsed onto one point")
        return line
