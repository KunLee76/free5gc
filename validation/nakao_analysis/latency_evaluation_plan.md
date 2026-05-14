# Latency Evaluation Plan

## 1. Goal

Evaluate whether a future AMF metadata retention/preparation policy can reduce repeated procedure latency without changing NAS/NGAP correctness.

Current validation does not prove latency reduction yet. It only establishes observability and candidate detection.

## 2. Baseline And Treatment

### Baseline

The baseline is the current free5GC AMF without retention.

Baseline behavior:

- normal UE registration
- normal PDU request handling
- no retained metadata beyond current AMF behavior
- no runtime policy changes

### Treatment

The treatment is a future AMF with a metadata retention/preparation policy.

Treatment behavior:

- metadata-oriented retention only
- no raw NAS security key retention
- no full security context reuse claim
- required NAS authentication/security checks still run
- no RAN transport binding retention
- no PDU dataplane state retention

## 3. Metrics

Primary AMF-side latency metrics:

- `initial_ue_to_registration_complete_ms`
- `registration_request_to_supi_associated_ms`
- `registration_complete_to_pdu_request_ms`
- `pdu_request_handling_latency_ms`

Control-plane work metrics:

- `NRF discovery count`
- `UDM/UDR/AUSF lookup count`
- `context create/delete count`

Reliability and resource metrics:

- `failure rate`
- `memory retained per UE`

## 4. Metric Definitions

`initial_ue_to_registration_complete_ms`:

Time from `NGAP_INITIAL_UE_MESSAGE` to `REGISTRATION_COMPLETE`.

`registration_request_to_supi_associated_ms`:

Time from `REGISTRATION_REQUEST` to `SUPI_ASSOCIATED`.

`registration_complete_to_pdu_request_ms`:

Time from `REGISTRATION_COMPLETE` to `PDU_SESSION_ESTABLISHMENT_REQUEST`.

`pdu_request_handling_latency_ms`:

Time from `PDU_SESSION_ESTABLISHMENT_REQUEST` to the next AMF-side terminal event for that request. In a request-only stage, this may be an error or failure marker rather than successful PDU session completion.

`NRF discovery count`:

Number of NRF discovery or NF selection attempts observed during a run.

`UDM/UDR/AUSF lookup count`:

Number of subscriber/authentication-related lookups or requests observed during a run.

`context create/delete count`:

Number of AMF/RAN UE context create and release/delete events observed during a run.

`failure rate`:

Failed runs divided by total attempted runs for the workload.

`memory retained per UE`:

Estimated or measured retained metadata memory per UE under the future policy.

## 5. Workloads

### Workload A: Single UE Registration

One UE performs registration.

Purpose:

- establish baseline registration latency
- verify registration event sequence
- measure context creation and SUPI/GUTI association timing

### Workload B: Registration + PDU Request

One UE performs registration and sends PDU Session Establishment Request.

Purpose:

- measure PDU request timing after registration
- observe AMF-side request handling
- count NRF/NSSF/SMF-related discovery attempts when enabled

### Workload C: Repeated Registration Within TTL

One UE repeatedly registers within TTL windows.

TTL variants:

- `5s`
- `30s`
- `60s`

Purpose:

- test whether metadata retention candidates correlate with repeated registration behavior
- compare baseline and treatment timings
- evaluate invalidation behavior

### Workload D: Multiple UEs Repeated Registration

Multiple UEs perform repeated registration within TTL windows.

Purpose:

- evaluate scalability
- measure memory retained per UE
- measure correctness under multiple SUPI/GUTI mappings
- detect mismatch or stale metadata risks

## 6. Experimental Method

For each workload:

1. Run baseline AMF without retention.
2. Collect AMF monitor trace.
3. Run offline analyzer.
4. Record metrics.
5. Run treatment AMF with future metadata policy.
6. Collect AMF monitor trace.
7. Run offline analyzer.
8. Compare baseline and treatment.

Recommended sample size:

- at least 30 successful attempts per workload per condition
- report median, p95, min, max, and failure rate

## 7. Expected Analysis Outputs

For each experiment:

- trace JSONL artifact
- analyzer JSON output
- markdown report
- candidate summary
- baseline vs treatment comparison table

Suggested comparison fields:

- workload name
- condition: baseline or treatment
- TTL
- attempts
- success count
- failure count
- median latency
- p95 latency
- NRF discovery count average
- UDM/UDR/AUSF lookup count average
- context create/delete count average
- memory retained per UE

## 8. Current Limitation

The current validation only proves:

- AMF monitor event generation
- registration observability
- PDU request observability
- offline candidate detection

It does not prove:

- latency reduction
- safe runtime metadata retention
- full PDU session success
- dataplane behavior
- UPF or `gtp5g` correctness

## 9. Next Step

Before implementing runtime policy, extend offline analysis to mark NRF/UDM/UDR/AUSF interaction counts from logs or future monitor events. Then design a minimal, explicitly guarded runtime metadata policy experiment.
