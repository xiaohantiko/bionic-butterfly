"""Minimal STL inspection using Python's standard library only."""
import collections
import math
import re
import struct


def stl_faces(path):
    data = path.read_bytes()
    if len(data) >= 84 and len(data) == 84 + 50 * struct.unpack_from('<I', data, 80)[0]:
        return [[struct.unpack_from('<3f', data, offset + 12 + k * 12) for k in range(3)]
                for offset in range(84, len(data), 50)]
    vertices = [tuple(map(float, xyz)) for xyz in re.findall(
        r'vertex\s+([-+\deE.]+)\s+([-+\deE.]+)\s+([-+\deE.]+)', data.decode())]
    assert vertices and len(vertices) % 3 == 0, (path, 'invalid ASCII STL')
    return [vertices[i:i + 3] for i in range(0, len(vertices), 3)]


def inspect(path):
    faces = stl_faces(path)
    edges = collections.defaultdict(list)
    volume = 0.0
    coords = []
    for index, (a, b, c) in enumerate(faces):
        assert all(math.isfinite(v) for point in (a, b, c) for v in point)
        coords.extend((a, b, c))
        ab = [b[i] - a[i] for i in range(3)]
        ac = [c[i] - a[i] for i in range(3)]
        cross = (ab[1]*ac[2]-ab[2]*ac[1], ab[2]*ac[0]-ab[0]*ac[2], ab[0]*ac[1]-ab[1]*ac[0])
        assert sum(v*v for v in cross) > 1e-18, (path, 'degenerate triangle')
        volume += (a[0]*(b[1]*c[2]-b[2]*c[1]) + a[1]*(b[2]*c[0]-b[0]*c[2])
                   + a[2]*(b[0]*c[1]-b[1]*c[0])) / 6
        for u, v in ((a, b), (b, c), (c, a)):
            u, v = tuple(round(x, 5) for x in u), tuple(round(x, 5) for x in v)
            assert u != v, (path, 'collapsed edge')
            edges[tuple(sorted((u, v)))].append((index, 1 if u < v else -1))
    adjacency = [set() for _ in faces]
    for edge, pair in edges.items():
        assert len(pair) == 2, (path, 'open or nonmanifold edge', edge)
        assert pair[0][1] + pair[1][1] == 0, (path, 'inconsistent face winding')
        a, b = pair[0][0], pair[1][0]
        adjacency[a].add(b)
        adjacency[b].add(a)
    seen, pending = {0}, [0]
    while pending:
        for neighbor in adjacency[pending.pop()] - seen:
            seen.add(neighbor)
            pending.append(neighbor)
    assert len(seen) == len(faces), (path, 'disconnected shells')
    assert math.isfinite(volume) and volume > 0, (path, 'invalid signed volume')
    low = [min(p[i] for p in coords) for i in range(3)]
    high = [max(p[i] for p in coords) for i in range(3)]
    return {'file': path.name, 'triangles': len(faces), 'closed_edges': True,
            'consistentFaceWinding': True, 'noDegenerateTriangles': True,
            'singleConnectedShell': True, 'bounds_mm': [low, high],
            'size_mm': [round(b-a, 5) for a, b in zip(low, high)],
            'volume_mm3': round(volume, 4), 'mass_is_measured': False}
