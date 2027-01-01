"""Typed contracts shared by the offline engine and the web service.

Only pydantic and the standard library may be imported here.
"""

from __future__ import annotations

import hashlib
import json
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator
from pydantic_core import PydanticCustomError

MAX_ABS_CLOCK_SKEW_MS = 250.0
# Light in silica fibre (group index ~1.468) covers about 204.2 km per millisecond.
FIBRE_KM_PER_MS = 204.2
# Tolerance for the rounding applied to exported timing values.
FLOOR_TOLERANCE_MS = 0.001

ID_PATTERN = r"^[a-z0-9_]{1,64}$"
PATH_PATTERN = r"^[A-Z0-9-]{1,64}$"

DscpClass = Literal["EF", "AF41", "BE"]
DropReason = Literal["tail_drop", "link_error"]


class Verdict(StrEnum):
    PASS = "PASS"
    CONDITIONAL_PASS = "CONDITIONAL_PASS"
    FAIL = "FAIL"


class TelemetryEvent(BaseModel):
    """One packet observation at one hop. Delays are one-way milliseconds."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, frozen=True)

    event_id: str = Field(min_length=1, max_length=200)
    scenario_id: str = Field(pattern=ID_PATTERN)
    path_id: str = Field(pattern=PATH_PATTERN)
    hop_seq: int = Field(ge=1, le=64)
    hop_count: int = Field(ge=1, le=64)
    node_from: str = Field(min_length=1, max_length=32)
    node_to: str = Field(min_length=1, max_length=32)
    dscp_class: DscpClass
    flow_id: int = Field(ge=0)
    seq: int = Field(ge=0)
    origin_ts_us: int = Field(ge=0, description="Send time at path ingress; drives windowing")
    tx_ts_us: int = Field(ge=0, description="Send time at this hop")
    packet_bytes: int = Field(ge=40, le=9216)
    link_rate_gbps: float = Field(gt=0, le=800)
    link_km: float = Field(ge=0, le=40000)
    propagation_ms: float
    serialization_ms: float
    switching_ms: float | None = None
    queueing_ms: float | None = None
    delay_ms: float | None = None
    queue_depth_pkts: int = Field(ge=0)
    dropped: bool
    drop_reason: DropReason | None = None
    clock_skew_ms: float

    @model_validator(mode="after")
    def _check_physics(self) -> TelemetryEvent:
        # Order matters: a clock step is the root cause of many negative delays.
        if abs(self.clock_skew_ms) > MAX_ABS_CLOCK_SKEW_MS:
            raise PydanticCustomError(
                "clock_skew",
                "abs(clock_skew_ms)={skew} exceeds {limit}",
                {"skew": abs(self.clock_skew_ms), "limit": MAX_ABS_CLOCK_SKEW_MS},
            )
        timings = (
            self.propagation_ms,
            self.serialization_ms,
            self.switching_ms,
            self.queueing_ms,
            self.delay_ms,
        )
        if any(value is not None and value < 0 for value in timings):
            raise PydanticCustomError("negative_delay", "delay components must be >= 0")
        if self.hop_seq > self.hop_count:
            raise PydanticCustomError("inconsistent_hop", "hop_seq exceeds hop_count")
        if self.propagation_ms + FLOOR_TOLERANCE_MS < self.link_km / FIBRE_KM_PER_MS:
            raise PydanticCustomError(
                "below_physical_floor", "propagation is faster than light in fibre"
            )
        expected_serialization = self.packet_bytes * 8 / (self.link_rate_gbps * 1e6)
        if abs(self.serialization_ms - expected_serialization) > FLOOR_TOLERANCE_MS:
            raise PydanticCustomError(
                "serialization_mismatch", "serialization_ms disagrees with size and rate"
            )
        if self.dropped:
            if self.delay_ms is not None or self.drop_reason is None:
                raise PydanticCustomError(
                    "inconsistent_drop", "dropped packets need drop_reason and no delay_ms"
                )
            return self
        if self.drop_reason is not None:
            raise PydanticCustomError("inconsistent_drop", "delivered packet has drop_reason")
        if self.delay_ms is None or self.switching_ms is None or self.queueing_ms is None:
            raise PydanticCustomError("missing_delay", "delivered packet lacks delay fields")
        floor = (
            self.propagation_ms + self.serialization_ms + self.switching_ms + self.queueing_ms
        )
        if self.delay_ms + FLOOR_TOLERANCE_MS < floor:
            raise PydanticCustomError(
                "below_physical_floor", "delay_ms is smaller than the sum of its components"
            )
        return self


class ClassThresholds(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    max_hop_p999_excess_ms: float = Field(gt=0)
    max_e2e_p999_ms: float = Field(gt=0)
    max_ipdv_p99_ms: float = Field(gt=0)
    max_loss_ratio: float = Field(ge=0, le=1)
    max_tail_loss_ratio: float = Field(ge=0, le=1)
    max_reorder_rate: float = Field(ge=0, le=1)
    starvation_queue_depth: int | None = Field(default=None, gt=0)


class SlaPolicy(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    policy_version: str
    window_seconds: int = Field(ge=1, le=3600)
    consecutive_windows: int = Field(ge=1)
    starvation_consecutive_windows: int = Field(ge=1)
    starvation_min_be_byte_share: float = Field(ge=0, le=1)
    min_samples_per_window: int = Field(ge=1)
    max_quarantine_ratio: float = Field(ge=0, le=1)
    classes: dict[DscpClass, ClassThresholds]


class BreachRecord(BaseModel):
    """A run of adjacent windows above one threshold."""

    model_config = ConfigDict(extra="forbid")

    path_id: str
    hop_seq: int | None = Field(description="None for an end-to-end breach")
    dscp_class: DscpClass
    metric: str
    threshold: float
    peak_observed: float
    first_window_start: str
    last_window_start: str
    window_count: int
    sustained: bool


class AcceptanceReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["1"] = "1"
    scenario_id: str
    verdict: Verdict
    verdict_reasons: list[str]
    policy_version: str
    policy_sha256: str
    evidence_sha256: str
    report_sha256: str = ""
    window_seconds: int
    consecutive_windows: int
    accepted_events: int
    quarantined_events: int
    quarantine_by_reason: dict[str, int]
    evaluated_windows: int
    qos_starvation_windows: int
    breaches: list[BreachRecord]
    transients: list[BreachRecord]
    warnings: list[str]
    worst_windows: list[dict[str, Any]]
    delay_budget: list[dict[str, Any]]

    def compute_digest(self) -> str:
        return sha256_json(self.model_dump(mode="json", exclude={"report_sha256"}))


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def sha256_json(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode()).hexdigest()


def diff_reports(base: AcceptanceReport, target: AcceptanceReport) -> dict[str, Any]:
    """Verdict and sustained-breach delta between two reports."""

    def index(report: AcceptanceReport) -> dict[str, float]:
        peaks: dict[str, float] = {}
        for b in report.breaches:
            hop = "e2e" if b.hop_seq is None else f"hop{b.hop_seq}"
            key = f"{b.path_id}|{hop}|{b.dscp_class}|{b.metric}"
            peaks[key] = max(b.peak_observed, peaks.get(key, b.peak_observed))
        return peaks

    def side(report: AcceptanceReport) -> dict[str, Any]:
        return {
            "scenario_id": report.scenario_id,
            "verdict": report.verdict.value,
            "sustained_breaches": len(report.breaches),
            "transients": len(report.transients),
            "quarantined_events": report.quarantined_events,
            "qos_starvation_windows": report.qos_starvation_windows,
            "policy_sha256": report.policy_sha256,
            "report_sha256": report.report_sha256,
        }

    left, right = index(base), index(target)
    return {
        "base": side(base),
        "target": side(target),
        "verdict_changed": base.verdict != target.verdict,
        "same_policy": base.policy_sha256 == target.policy_sha256,
        "breaches_added": sorted(right.keys() - left.keys()),
        "breaches_resolved": sorted(left.keys() - right.keys()),
        "breaches_changed": [
            {"key": k, "base_peak": left[k], "target_peak": right[k]}
            for k in sorted(left.keys() & right.keys())
            if left[k] != right[k]
        ],
    }
