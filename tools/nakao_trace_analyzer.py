#!/usr/bin/env python3
"""Offline analyzer for Nakao AMF monitor JSONL traces."""

from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
from pathlib import Path
from typing import Any


REQUIRED_FIELDS = ("timestamp", "layer", "event_type", "procedure")
DEFAULT_INPUTS = (
    "validation/nakao_registration/amf_event_trace.registration_only.jsonl",
    "validation/nakao_pdu_request/amf_event_trace.pdu_request.jsonl",
)
DEFAULT_OUT_DIR = "validation/nakao_analysis"


def parse_timestamp(value: str) -> dt.datetime:
    if not isinstance(value, str):
        raise ValueError("timestamp is not a string")
    raw = value
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    if "." in raw:
        prefix, suffix = raw.split(".", 1)
        tz = ""
        if "+" in suffix:
            fraction, tz = suffix.split("+", 1)
            tz = "+" + tz
        elif "-" in suffix:
            fraction, tz = suffix.split("-", 1)
            tz = "-" + tz
        else:
            fraction = suffix
        fraction = (fraction + "000000")[:6]
        raw = prefix + "." + fraction + tz
    parsed = dt.datetime.fromisoformat(raw)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt.timezone.utc)
    return parsed.astimezone(dt.timezone.utc)


def format_timestamp(value: dt.datetime | None) -> str | None:
    if value is None:
        return None
    return value.astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def load_trace(path: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    events: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as trace_file:
        for line_number, line in enumerate(trace_file, 1):
            line = line.strip()
            if not line:
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError as exc:
                errors.append(
                    {
                        "file": str(path),
                        "line": line_number,
                        "error": "json_decode_error",
                        "detail": str(exc),
                    }
                )
                continue

            missing = [field for field in REQUIRED_FIELDS if field not in event or event[field] in (None, "")]
            if missing:
                errors.append(
                    {
                        "file": str(path),
                        "line": line_number,
                        "error": "missing_required_fields",
                        "missing_fields": missing,
                    }
                )

            try:
                parsed_ts = parse_timestamp(event.get("timestamp", ""))
            except Exception as exc:  # noqa: BLE001 - keep analyzer diagnostic-friendly
                parsed_ts = None
                errors.append(
                    {
                        "file": str(path),
                        "line": line_number,
                        "error": "timestamp_parse_error",
                        "detail": str(exc),
                    }
                )

            event["_file"] = str(path)
            event["_line"] = line_number
            event["_timestamp_dt"] = parsed_ts
            event["_timestamp_normalized"] = format_timestamp(parsed_ts)
            events.append(event)
    return events, errors


def should_start_new_run(
    current: list[dict[str, Any]],
    event: dict[str, Any],
    split_gap_seconds: float,
) -> bool:
    if not current:
        return True

    event_type = event.get("event_type")
    previous = current[-1]
    current_types = {item.get("event_type") for item in current}
    previous_ts = previous.get("_timestamp_dt")
    event_ts = event.get("_timestamp_dt")
    gap_seconds = None
    if previous_ts is not None and event_ts is not None:
        gap_seconds = (event_ts - previous_ts).total_seconds()

    if gap_seconds is not None and gap_seconds > split_gap_seconds:
        return True

    terminal_seen = bool(
        current_types
        & {
            "REGISTRATION_COMPLETE",
            "PDU_SESSION_ESTABLISHMENT_REQUEST",
            "RAN_UE_CONTEXT_RELEASE",
        }
    )
    if event_type == "RAN_UE_CONTEXT_CREATE" and terminal_seen:
        return True

    return False


def split_runs(
    events: list[dict[str, Any]],
    split_gap_seconds: float,
) -> list[list[dict[str, Any]]]:
    runs: list[list[dict[str, Any]]] = []
    current: list[dict[str, Any]] = []
    for event in events:
        if should_start_new_run(current, event, split_gap_seconds):
            if current:
                runs.append(current)
            current = [event]
        else:
            current.append(event)
    if current:
        runs.append(current)
    return runs


def counter_dict(values: list[Any]) -> dict[str, int]:
    return dict(collections.Counter(str(value) for value in values if value is not None))


def non_null_unique(events: list[dict[str, Any]], field: str) -> list[Any]:
    seen: list[Any] = []
    for event in events:
        value = event.get(field)
        if value is not None and value not in seen:
            seen.append(value)
    return seen


def first_timestamp(events: list[dict[str, Any]], event_type: str) -> dt.datetime | None:
    for event in events:
        if event.get("event_type") == event_type:
            return event.get("_timestamp_dt")
    return None


def last_timestamp(events: list[dict[str, Any]], event_type: str) -> dt.datetime | None:
    for event in reversed(events):
        if event.get("event_type") == event_type:
            return event.get("_timestamp_dt")
    return None


def milliseconds_between(start: dt.datetime | None, end: dt.datetime | None) -> float | None:
    if start is None or end is None:
        return None
    return round((end - start).total_seconds() * 1000, 3)


def summarize_run(run_id: str, events: list[dict[str, Any]]) -> dict[str, Any]:
    event_types = [event.get("event_type") for event in events]
    layers = [event.get("layer") for event in events]
    start_ts = events[0].get("_timestamp_dt") if events else None
    end_ts = events[-1].get("_timestamp_dt") if events else None

    ngap_initial = first_timestamp(events, "NGAP_INITIAL_UE_MESSAGE")
    registration_request = first_timestamp(events, "REGISTRATION_REQUEST")
    supi_associated = first_timestamp(events, "SUPI_ASSOCIATED")
    registration_complete = last_timestamp(events, "REGISTRATION_COMPLETE")
    pdu_request = first_timestamp(events, "PDU_SESSION_ESTABLISHMENT_REQUEST")
    ran_create = first_timestamp(events, "RAN_UE_CONTEXT_CREATE")
    ran_release = last_timestamp(events, "RAN_UE_CONTEXT_RELEASE")

    return {
        "run_id": run_id,
        "source_file": events[0].get("_file") if events else None,
        "start_timestamp": format_timestamp(start_ts),
        "end_timestamp": format_timestamp(end_ts),
        "duration_ms": milliseconds_between(start_ts, end_ts),
        "event_count_total": len(events),
        "event_count_by_layer": counter_dict(layers),
        "event_count_by_type": counter_dict(event_types),
        "unique_supi": non_null_unique(events, "supi"),
        "unique_guti": non_null_unique(events, "guti"),
        "unique_ran_ue_ngap_id": non_null_unique(events, "ran_ue_ngap_id"),
        "unique_amf_ue_ngap_id": non_null_unique(events, "amf_ue_ngap_id"),
        "registration_complete_observed": "REGISTRATION_COMPLETE" in event_types,
        "pdu_request_observed": "PDU_SESSION_ESTABLISHMENT_REQUEST" in event_types,
        "ran_context_release_observed": "RAN_UE_CONTEXT_RELEASE" in event_types,
        "time_initial_ue_to_registration_request_ms": milliseconds_between(
            ngap_initial, registration_request
        ),
        "time_registration_request_to_supi_associated_ms": milliseconds_between(
            registration_request, supi_associated
        ),
        "time_registration_request_to_registration_complete_ms": milliseconds_between(
            registration_request, registration_complete
        ),
        "time_initial_ue_to_registration_complete_ms": milliseconds_between(
            ngap_initial, registration_complete
        ),
        "time_registration_complete_to_pdu_request_ms": milliseconds_between(
            registration_complete, pdu_request
        ),
        "time_ran_context_create_to_release_ms": milliseconds_between(ran_create, ran_release),
        "events": [
            {
                "line": event.get("_line"),
                "timestamp": event.get("_timestamp_normalized"),
                "layer": event.get("layer"),
                "event_type": event.get("event_type"),
                "supi": event.get("supi"),
                "guti": event.get("guti"),
                "ran_ue_ngap_id": event.get("ran_ue_ngap_id"),
                "amf_ue_ngap_id": event.get("amf_ue_ngap_id"),
                "pdu_session_id": event.get("pdu_session_id"),
                "procedure": event.get("procedure"),
            }
            for event in events
        ],
    }


def summarize_overall(
    input_paths: list[Path],
    events: list[dict[str, Any]],
    run_summaries: list[dict[str, Any]],
    errors: list[dict[str, Any]],
) -> dict[str, Any]:
    return {
        "input_files": [str(path) for path in input_paths],
        "event_count_total": len(events),
        "event_count_by_layer": counter_dict([event.get("layer") for event in events]),
        "event_count_by_type": counter_dict([event.get("event_type") for event in events]),
        "unique_supi_count": len(set(event.get("supi") for event in events if event.get("supi"))),
        "unique_guti_count": len(set(event.get("guti") for event in events if event.get("guti"))),
        "detected_run_count": len(run_summaries),
        "registration_complete_observed": any(
            run["registration_complete_observed"] for run in run_summaries
        ),
        "pdu_request_observed": any(run["pdu_request_observed"] for run in run_summaries),
        "ran_context_release_observed": any(
            run["ran_context_release_observed"] for run in run_summaries
        ),
        "events_missing_required_fields": sum(
            1 for error in errors if error["error"] == "missing_required_fields"
        ),
        "validation_error_count": len(errors),
    }


def primary_identity(run: dict[str, Any], field: str) -> Any:
    values = run.get(field, [])
    return values[-1] if values else None


def generate_candidates(run_summaries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    safe_targets = [
        "amf_ue_context_metadata",
        "guti_mapping_metadata",
        "subscription_slice_dnn_metadata",
        "security_context_status_metadata",
    ]

    for run in run_summaries:
        supi = primary_identity(run, "unique_supi")
        guti = primary_identity(run, "unique_guti")
        evidence = [event["event_type"] for event in run["events"]]

        if run["registration_complete_observed"] and supi:
            candidates.append(
                {
                    "candidate_id": f"{run['run_id']}-registration-metadata",
                    "run_id": run["run_id"],
                    "supi": supi,
                    "guti": guti,
                    "reason": "successful_registration_metadata_candidate",
                    "evidence_events": [
                        item
                        for item in (
                            "SUPI_ASSOCIATED",
                            "GUTI_ASSOCIATED",
                            "REGISTRATION_COMPLETE",
                        )
                        if item in evidence
                    ],
                    "suggested_retention_targets": safe_targets,
                    "confidence": "medium",
                    "constraints": [
                        "Do not retain raw NAS security keys.",
                        "Do not assume full security context reuse without correctness checks.",
                        "Retain metadata only until a future runtime design proves safety.",
                    ],
                }
            )

        if run["pdu_request_observed"] and supi:
            candidates.append(
                {
                    "candidate_id": f"{run['run_id']}-pdu-request-metadata",
                    "run_id": run["run_id"],
                    "supi": supi,
                    "guti": guti,
                    "reason": "pdu_request_after_registration_candidate",
                    "evidence_events": [
                        item
                        for item in (
                            "REGISTRATION_COMPLETE",
                            "NGAP_UPLINK_NAS_TRANSPORT",
                            "PDU_SESSION_ESTABLISHMENT_REQUEST",
                        )
                        if item in evidence
                    ],
                    "suggested_retention_targets": [
                        "amf_ue_context_metadata",
                        "guti_mapping_metadata",
                        "subscription_slice_dnn_metadata",
                        "recent_nf_discovery_metadata",
                        "security_context_status_metadata",
                    ],
                    "confidence": "medium",
                    "constraints": [
                        "Request-only evidence does not validate full PDU session success.",
                        "NSSF/SMF/UPF behavior must be evaluated separately.",
                        "No raw keys or full security context are proposed for retention.",
                    ],
                }
            )

        if run["ran_context_release_observed"]:
            candidates.append(
                {
                    "candidate_id": f"{run['run_id']}-ran-release-metadata",
                    "run_id": run["run_id"],
                    "supi": supi,
                    "guti": guti,
                    "reason": "ran_context_release_observed_candidate",
                    "evidence_events": ["RAN_UE_CONTEXT_RELEASE"],
                    "suggested_retention_targets": [
                        "amf_ue_context_metadata",
                        "guti_mapping_metadata",
                    ],
                    "confidence": "low",
                    "constraints": [
                        "RAN transport bindings should not be retained.",
                        "Only metadata-level retention should be considered.",
                    ],
                }
            )

    return candidates


def markdown_table(headers: list[str], rows: list[list[Any]]) -> str:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join("" if item is None else str(item) for item in row) + " |")
    return "\n".join(lines)


def write_report(
    out_path: Path,
    overall: dict[str, Any],
    run_summaries: list[dict[str, Any]],
    candidates: list[dict[str, Any]],
) -> None:
    run_rows = [
        [
            run["run_id"],
            Path(run["source_file"]).name,
            run["event_count_total"],
            ",".join(str(item) for item in run["unique_supi"]),
            ",".join(str(item) for item in run["unique_guti"]),
            run["registration_complete_observed"],
            run["pdu_request_observed"],
            run["ran_context_release_observed"],
            run["time_initial_ue_to_registration_complete_ms"],
            run["time_registration_complete_to_pdu_request_ms"],
        ]
        for run in run_summaries
    ]

    event_rows = sorted(overall["event_count_by_type"].items())
    candidate_rows = [
        [
            candidate["candidate_id"],
            candidate["run_id"],
            candidate["reason"],
            candidate.get("supi"),
            candidate.get("guti"),
            candidate["confidence"],
            ", ".join(candidate["suggested_retention_targets"]),
        ]
        for candidate in candidates
    ]

    text = [
        "# Nakao Offline Trace Analysis Report",
        "",
        "## Inputs",
        "",
        *[f"- `{path}`" for path in overall["input_files"]],
        "",
        "## Overall Metrics",
        "",
        f"- Total events: `{overall['event_count_total']}`",
        f"- Detected runs: `{overall['detected_run_count']}`",
        f"- Unique SUPI count: `{overall['unique_supi_count']}`",
        f"- Unique GUTI count: `{overall['unique_guti_count']}`",
        f"- Registration complete observed: `{overall['registration_complete_observed']}`",
        f"- PDU request observed: `{overall['pdu_request_observed']}`",
        f"- RAN context release observed: `{overall['ran_context_release_observed']}`",
        f"- Validation error count: `{overall['validation_error_count']}`",
        f"- Events missing required fields: `{overall['events_missing_required_fields']}`",
        "",
        "## Event Counts",
        "",
        markdown_table(["event_type", "count"], [[key, value] for key, value in event_rows]),
        "",
        "## Detected Runs",
        "",
        markdown_table(
            [
                "run_id",
                "source",
                "events",
                "supi",
                "guti",
                "registration_complete",
                "pdu_request",
                "ran_release",
                "initial_to_registration_complete_ms",
                "registration_complete_to_pdu_request_ms",
            ],
            run_rows,
        ),
        "",
        "## Retention Candidates",
        "",
        markdown_table(
            [
                "candidate_id",
                "run_id",
                "reason",
                "supi",
                "guti",
                "confidence",
                "suggested_metadata_targets",
            ],
            candidate_rows,
        )
        if candidate_rows
        else "No candidates found.",
        "",
        "## Safety Note",
        "",
        "This report proposes metadata-oriented candidates only. It does not suggest retaining raw NAS security keys or reusing a full security context without additional correctness and security checks.",
    ]
    out_path.write_text("\n".join(text) + "\n", encoding="utf-8")


def write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Analyze Nakao AMF monitor JSONL traces.")
    parser.add_argument(
        "--input",
        action="append",
        dest="inputs",
        help="Input JSONL trace path. May be repeated.",
    )
    parser.add_argument(
        "--out-dir",
        default=DEFAULT_OUT_DIR,
        help=f"Output directory. Default: {DEFAULT_OUT_DIR}",
    )
    parser.add_argument(
        "--split-gap-seconds",
        type=float,
        default=10.0,
        help="Start a new run when consecutive events are separated by this many seconds.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    input_paths = [Path(path) for path in (args.inputs or DEFAULT_INPUTS)]
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    all_events: list[dict[str, Any]] = []
    all_errors: list[dict[str, Any]] = []
    per_file_runs: list[list[dict[str, Any]]] = []

    for path in input_paths:
        events, errors = load_trace(path)
        all_events.extend(events)
        all_errors.extend(errors)
        per_file_runs.extend(split_runs(events, args.split_gap_seconds))

    run_summaries = [
        summarize_run(f"run_{index:03d}", run)
        for index, run in enumerate(per_file_runs, 1)
    ]
    overall = summarize_overall(input_paths, all_events, run_summaries, all_errors)
    candidates = generate_candidates(run_summaries)

    analysis = {
        "overall": overall,
        "runs": run_summaries,
        "validation_errors": all_errors,
    }
    candidate_doc = {
        "generated_from": [str(path) for path in input_paths],
        "candidate_count": len(candidates),
        "candidates": candidates,
        "safety_note": "Metadata-oriented candidates only. Do not retain raw NAS security keys or assume full security context reuse without additional correctness and security checks.",
    }

    write_json(out_dir / "trace_analysis.json", analysis)
    write_json(out_dir / "retention_candidates.json", candidate_doc)
    write_report(out_dir / "trace_analysis_report.md", overall, run_summaries, candidates)

    print(f"Generated: {out_dir / 'trace_analysis_report.md'}")
    print(f"Generated: {out_dir / 'trace_analysis.json'}")
    print(f"Generated: {out_dir / 'retention_candidates.json'}")
    print(f"Detected runs: {overall['detected_run_count']}")
    print(f"Retention candidates: {len(candidates)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
