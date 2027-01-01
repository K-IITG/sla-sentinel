"""Deterministic synthetic backbone telemetry.

Topology and distances are illustrative; they are not a real carrier network.
Every random draw comes from a ``random.Random`` seeded by the scenario name, so
the same code produces the same rows on every run.
"""

from __future__ import annotations

import random
import zlib
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

from packet_sla_audit.contracts import FIBRE_KM_PER_MS

EPOCH_US = 1_767_225_600_000_000  # 2026-01-01T00:00:00Z
WINDOW_US = 30_000_000
DEFAULT_WINDOWS = 12
DEFAULT_PACKETS_PER_WINDOW = 1200


@dataclass(frozen=True)
class Hop:
    node_from: str
    node_to: str
    km: float
    rate_gbps: float


PATHS: dict[str, tuple[Hop, ...]] = {
    "POP-BOM-LON-01": (
        Hop("BOM", "MRS", 7500, 100),
        Hop("MRS", "PAR", 780, 100),
        Hop("PAR", "LON", 460, 10),
    ),
    "POP-BOM-FRA-02": (
        Hop("BOM", "MRS", 7500, 100),
        Hop("MRS", "ZRH", 700, 100),
        Hop("ZRH", "FRA", 420, 10),
    ),
}

# DSCP class -> (packet bytes, mean nominal queueing ms)
CLASSES: dict[str, tuple[int, float]] = {
    "EF": (200, 0.04),
    "AF41": (800, 0.25),
    "BE": (1400, 1.0),
}

SCENARIOS: dict[str, str] = {
    "clean_handover": "Nominal load on both paths.",
    "ef_starvation": "Bulk BE burst starves EF/AF41 on POP-BOM-LON-01 hop 1, windows 4-7.",
    "clock_skew_flap": "NTP/PTP clock steps on POP-BOM-FRA-02 hop 2.",
    "borderline_hysteresis": "EF micro-spikes on POP-BOM-LON-01 hop 2 in windows 2, 5-6 and 9.",
}


def generate(
    scenario_id: str,
    windows: int = DEFAULT_WINDOWS,
    packets_per_window: int = DEFAULT_PACKETS_PER_WINDOW,
) -> Iterator[dict[str, Any]]:
    """Yield raw telemetry rows for a scripted scenario."""
    if scenario_id not in SCENARIOS:
        raise ValueError(f"unknown scenario {scenario_id!r}; choose from {sorted(SCENARIOS)}")
    for path_index, (path_id, hops) in enumerate(PATHS.items()):
        for class_index, dscp in enumerate(CLASSES):
            seed = zlib.crc32(f"{scenario_id}|{path_id}|{dscp}".encode())
            yield from _flow(
                scenario_id,
                path_id,
                hops,
                dscp,
                path_index * 10 + class_index,
                random.Random(seed),
                windows,
                packets_per_window,
            )


def _flow(
    scenario_id: str,
    path_id: str,
    hops: tuple[Hop, ...],
    dscp: str,
    flow_id: int,
    rng: random.Random,
    windows: int,
    per_window: int,
) -> Iterator[dict[str, Any]]:
    base_bytes, mean_queue = CLASSES[dscp]
    spacing_us = WINDOW_US // per_window
    train_follower = False
    previous_origin = 0
    for seq in range(windows * per_window):
        window = seq // per_window
        origin = EPOCH_US + seq * spacing_us
        # Occasionally two packets leave back to back and the first takes a slower
        # ECMP/LAG member, which reorders the pair.
        if train_follower:
            origin = previous_origin + 20
        reorder_leader = (
            not train_follower and seq % per_window < per_window - 1 and rng.random() < 0.0005
        )
        train_follower = reorder_leader
        previous_origin = origin
        tx = origin

        for hop_seq, hop in enumerate(hops, start=1):
            packet_bytes = base_bytes
            queueing = rng.expovariate(1 / mean_queue)
            depth = rng.randint(0, 12)
            drop_reason: str | None = None
            if rng.random() < 0.00001:
                drop_reason = "link_error"

            burst = (
                scenario_id == "ef_starvation"
                and path_id == "POP-BOM-LON-01"
                and hop_seq == 1
                and 4 <= window <= 7
            )
            if burst:
                if dscp == "BE":
                    packet_bytes = 9000
                    queueing = rng.uniform(1.0, 6.0)
                    depth = rng.randint(200, 500)
                    if rng.random() < 0.01:
                        drop_reason = "tail_drop"
                else:
                    queueing = rng.uniform(8.0, 30.0)
                    depth = rng.randint(450, 900)
                    if rng.random() < 0.03:
                        drop_reason = "tail_drop"

            if (
                scenario_id == "borderline_hysteresis"
                and path_id == "POP-BOM-LON-01"
                and hop_seq == 2
                and dscp == "EF"
                and window in (2, 5, 6, 9)
                and rng.random() < 0.01
            ):
                queueing = rng.uniform(6.0, 8.0)
                depth = rng.randint(40, 90)

            propagation = round(hop.km / FIBRE_KM_PER_MS, 6)
            serialization = round(packet_bytes * 8 / (hop.rate_gbps * 1e6), 6)
            switching = round(rng.uniform(0.008, 0.02), 6)
            queueing = round(queueing, 6)
            extra = 0.4 if reorder_leader and hop_seq == 1 else 0.0
            delay = round(propagation + serialization + switching + queueing + extra, 6)
            skew = round(rng.gauss(0.0, 0.4), 4)

            if (
                scenario_id == "clock_skew_flap"
                and path_id == "POP-BOM-FRA-02"
                and hop_seq == 2
                and window in (3, 5, 8)
                and rng.random() < 0.06
            ):
                # A clock step corrupts the measured one-way delay by the offset.
                skew = round(rng.choice((-1, 1)) * rng.uniform(300, 900), 4)
                delay = round(delay + skew, 6)

            dropped = drop_reason is not None
            yield {
                "event_id": f"{scenario_id}:{path_id}:{hop_seq}:{dscp}:{flow_id}:{seq}",
                "scenario_id": scenario_id,
                "path_id": path_id,
                "hop_seq": hop_seq,
                "hop_count": len(hops),
                "node_from": hop.node_from,
                "node_to": hop.node_to,
                "dscp_class": dscp,
                "flow_id": flow_id,
                "seq": seq,
                "origin_ts_us": origin,
                "tx_ts_us": tx,
                "packet_bytes": packet_bytes,
                "link_rate_gbps": hop.rate_gbps,
                "link_km": hop.km,
                "propagation_ms": propagation,
                "serialization_ms": serialization,
                "switching_ms": None if dropped else switching,
                "queueing_ms": None if dropped else queueing,
                "delay_ms": None if dropped else delay,
                "queue_depth_pkts": depth,
                "dropped": dropped,
                "drop_reason": drop_reason,
                "clock_skew_ms": skew,
            }
            if dropped:
                break
            tx += int(round((propagation + serialization + switching + queueing) * 1000))
