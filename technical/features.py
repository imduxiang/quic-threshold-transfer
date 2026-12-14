"""Features available to a passive observer of grouped encrypted QUIC traffic."""
from __future__ import annotations

from collections import defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np
from scapy.all import IP, UDP, PcapReader


def _stats(values: list[float]) -> list[float]:
    if not values:
        return [0.0] * 5
    array = np.asarray(values, dtype=float)
    return [float(x) for x in (array.mean(), array.std(), np.percentile(array, 25),
                               np.median(array), np.percentile(array, 75))]


def extract_features(path: str | Path, server_port: int) -> dict[str, float]:
    """Use only timestamp, datagram size, direction, and anonymous connection grouping."""
    events: list[tuple[float, int, int, int]] = []
    with PcapReader(str(path)) as packets:
        for packet in packets:
            if IP not in packet or UDP not in packet:
                continue
            udp = packet[UDP]
            if udp.dport == server_port:
                client_port, direction = int(udp.sport), 1
            elif udp.sport == server_port:
                client_port, direction = int(udp.dport), -1
            else:
                continue
            events.append((float(packet.time), int(len(bytes(udp.payload))), direction, client_port))
    if not events:
        raise ValueError(f"No UDP data for server port {server_port}: {path}")
    events.sort()
    start = events[0][0]
    by_connection: dict[int, list[tuple[float, int, int]]] = defaultdict(list)
    for at, length, direction, port in events:
        by_connection[port].append((at - start, length, direction))
    connections = sorted(by_connection.values(), key=lambda seq: seq[0][0])
    times = [event[0] - start for event in events]
    lengths = [event[1] for event in events]
    gaps_ms = [1000 * (b - a) for a, b in zip(times, times[1:])]
    upstream = [length for _, length, direction, _ in events if direction == 1]
    downstream = [length for _, length, direction, _ in events if direction == -1]
    out: dict[str, float] = {
        "stat_connections": float(len(connections)),
        "stat_duration_s": float(times[-1]),
        "stat_packets": float(len(events)),
        "stat_up_fraction": float(len(upstream) / len(events)),
    }
    for name, vals in (("stat_length", lengths), ("stat_up_length", upstream),
                       ("stat_down_length", downstream), ("stat_gap_ms", gaps_ms)):
        for suffix, value in zip(("mean", "std", "p25", "p50", "p75"), _stats(vals)):
            out[f"{name}_{suffix}"] = value

    # Fixed-length signed packet and gap representation, with no port values.
    for i in range(32):
        if i < len(events):
            at, size, direction, _ = events[i]
            out[f"seq_size_{i:02d}"] = float(direction * size)
            out[f"seq_gap_{i:02d}"] = float(0 if i == 0 else min(1000, 1000 * (at - events[i - 1][0])))
        else:
            out[f"seq_size_{i:02d}"] = 0.0
            out[f"seq_gap_{i:02d}"] = 0.0

    # Cross-connection summaries. These are observable without STREAM IDs.
    up_events = [(at - start, port, size) for at, size, direction, port in events if direction == 1]
    switches = sum(a[1] != b[1] for a, b in zip(up_events, up_events[1:]))
    out["joint_switch_fraction"] = float(switches / max(1, len(up_events) - 1))
    out["joint_near_switch_fraction"] = float(sum(
        a[1] != b[1] and b[0] - a[0] <= .01 for a, b in zip(up_events, up_events[1:])
    ) / max(1, len(up_events) - 1))
    per_conn_bytes = [sum(size for _, size, direction in seq if direction == 1) for seq in connections]
    per_conn_packets = [sum(direction == 1 for _, _, direction in seq) for seq in connections]
    out["joint_up_bytes_cv"] = float(np.std(per_conn_bytes) / max(1, np.mean(per_conn_bytes)))
    out["joint_up_packets_cv"] = float(np.std(per_conn_packets) / max(1, np.mean(per_conn_packets)))
    starts = [seq[0][0] for seq in connections]
    out["joint_start_spread_s"] = float(max(starts) - min(starts))
    # Pairwise 20 ms bin correlations of upstream bytes.
    end = max(times[-1], .02)
    bins = min(1000, max(2, int(end / .02) + 1))
    series = []
    for seq in connections:
        hist = np.zeros(bins)
        for at, size, direction in seq:
            if direction == 1:
                hist[min(bins - 1, int(at / end * bins))] += size
        series.append(hist)
    corr = []
    for a, b in combinations(series, 2):
        if a.std() > 0 and b.std() > 0:
            corr.append(float(np.corrcoef(a, b)[0, 1]))
    out["joint_pair_corr_mean"] = float(np.mean(corr)) if corr else 0.0
    return out


FEATURE_GROUPS = {
    "stats": lambda name: name.startswith("stat_"),
    "sequence": lambda name: name.startswith("stat_") or name.startswith("seq_"),
    "joint": lambda name: name.startswith("stat_") or name.startswith("joint_"),
    "all": lambda _name: True,
}
