# Context Retention Policy Design

## 1. Purpose

This document sketches a future context retention policy for latency-reduction experiments. It is design-only documentation. It does not change AMF runtime behavior, NAS/NGAP behavior, or context release behavior.

The current work has established observability through the AMF monitor and offline trace analyzer. The next research question is whether selected metadata can help identify future opportunities for reducing repeated procedure latency.

## 2. Component Boundary

### Current Implemented Monitor

The implemented AMF monitor records structured AMF-side events into `amf_event_trace.jsonl`.

Observed event categories include:

- `context_lifecycle`
- `ngap_ingress`
- `ue_procedure`

The monitor is passive. It records events but does not change AMF behavior.

### Offline Analyzer

The offline analyzer reads JSONL traces after experiments complete. It detects runs, computes timing metrics, and emits metadata-oriented retention candidates.

The analyzer does not control AMF behavior and does not retain runtime state.

### Future Runtime Policy

A future runtime policy may use metadata-oriented hints to prepare or retain lightweight metadata across short intervals. This future policy is not implemented yet.

Any future runtime policy must be guarded by correctness and security checks. It must not imply that raw NAS security keys or full security context can be reused without additional verification.

## 3. Metadata-Oriented Retention Targets

Allowed candidate targets are metadata-oriented only:

- `amf_ue_context_metadata`
- `guti_mapping_metadata`
- `subscription_slice_dnn_metadata`
- `recent_nf_discovery_metadata`
- `security_context_status_metadata`

These targets represent identifiers, associations, subscription/slice/DNN descriptors, discovery hints, and high-level status indicators. They do not include raw NAS security keys.

## 4. Explicit Non-Targets

The policy must not retain:

- raw NAS security keys
- full security context as a reusable authorization object
- RAN transport bindings
- SCTP association state
- active NGAP transport state
- PDU dataplane state
- UPF tunnel state
- routing or iptables state

## 5. TTL Options

Initial TTL options for future experiments:

- `5s`: conservative short-window metadata retention
- `30s`: moderate window for quick reconnect/retry scenarios
- `60s`: broader window for repeated registration experiments

TTL must be enforced per UE metadata entry. When the age exceeds TTL, the retained metadata must be invalidated.

## 6. Invalidation Conditions

Retained metadata must be invalidated when any of the following occurs:

- explicit deregistration
- security failure
- SUPI/GUTI mismatch
- PLMN/slice mismatch
- AMF restart
- context age exceeds TTL

Future implementations may add more invalidation conditions, but these are the minimum required for a safe PoC design.

## 7. Correctness Guards

The policy must follow these guards:

- never skip required NAS authentication/security checks in this PoC
- never retain raw NAS security keys
- never assume full security context reuse is safe
- never retain RAN transport bindings
- never retain PDU dataplane state
- never alter NAS/NGAP message semantics
- never change context release behavior without a separate design review

## 8. Candidate Interpretation

Offline candidates indicate that a UE/run has enough metadata evidence to be considered in a future retention experiment. They are not runtime authorization decisions.

Examples:

- A run with `SUPI_ASSOCIATED` and `REGISTRATION_COMPLETE` may produce an `amf_ue_context_metadata` candidate.
- A run with `PDU_SESSION_ESTABLISHMENT_REQUEST` may produce `subscription_slice_dnn_metadata` and `recent_nf_discovery_metadata` candidates.
- A run with `RAN_UE_CONTEXT_RELEASE` may suggest that only metadata should be considered; RAN transport state must not be retained.

## 9. Future Policy Flow

A future runtime policy could follow this high-level flow:

1. Observe successful registration.
2. Extract metadata-only descriptors.
3. Store metadata with SUPI/GUTI keys and TTL.
4. On future registration or PDU request, check metadata presence.
5. Apply correctness guards and invalidation checks.
6. Use metadata only as preparation or hinting input.
7. Continue required NAS authentication/security procedures.
8. Expire metadata after TTL or invalidation.

## 10. Current Status

Current validation proves observability and candidate detection only. It does not prove latency reduction, security safety, or correctness of runtime retention.
