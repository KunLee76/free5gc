# Nakao Offline Trace Analysis Report

## Inputs

- `validation/nakao_registration/amf_event_trace.registration_only.jsonl`
- `validation/nakao_pdu_request/amf_event_trace.pdu_request.jsonl`

## Overall Metrics

- Total events: `33`
- Detected runs: `3`
- Unique SUPI count: `1`
- Unique GUTI count: `2`
- Registration complete observed: `True`
- PDU request observed: `True`
- RAN context release observed: `True`
- Validation error count: `0`
- Events missing required fields: `0`

## Event Counts

| event_type | count |
| --- | --- |
| AMF_UE_CONTEXT_CREATE | 3 |
| GUTI_ASSOCIATED | 3 |
| NGAP_INITIAL_UE_MESSAGE | 3 |
| NGAP_UPLINK_NAS_TRANSPORT | 10 |
| PDU_SESSION_ESTABLISHMENT_REQUEST | 1 |
| RAN_UE_CONTEXT_CREATE | 3 |
| RAN_UE_CONTEXT_RELEASE | 1 |
| REGISTRATION_COMPLETE | 3 |
| REGISTRATION_REQUEST | 3 |
| SUPI_ASSOCIATED | 3 |

## Detected Runs

| run_id | source | events | supi | guti | registration_complete | pdu_request | ran_release | initial_to_registration_complete_ms | registration_complete_to_pdu_request_ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| run_001 | amf_event_trace.registration_only.jsonl | 10 | imsi-208930000000001 | 20893cafe0000000001 | True | False | False | 323.885 |  |
| run_002 | amf_event_trace.pdu_request.jsonl | 10 | imsi-208930000000001 | 20893cafe0000000001 | True | False | False | 323.885 |  |
| run_003 | amf_event_trace.pdu_request.jsonl | 13 | imsi-208930000000001 | 20893cafe0000000002 | True | True | True | 296.332 | 0.244 |

## Retention Candidates

| candidate_id | run_id | reason | supi | guti | confidence | suggested_metadata_targets |
| --- | --- | --- | --- | --- | --- | --- |
| run_001-registration-metadata | run_001 | successful_registration_metadata_candidate | imsi-208930000000001 | 20893cafe0000000001 | medium | amf_ue_context_metadata, guti_mapping_metadata, subscription_slice_dnn_metadata, security_context_status_metadata |
| run_002-registration-metadata | run_002 | successful_registration_metadata_candidate | imsi-208930000000001 | 20893cafe0000000001 | medium | amf_ue_context_metadata, guti_mapping_metadata, subscription_slice_dnn_metadata, security_context_status_metadata |
| run_003-registration-metadata | run_003 | successful_registration_metadata_candidate | imsi-208930000000001 | 20893cafe0000000002 | medium | amf_ue_context_metadata, guti_mapping_metadata, subscription_slice_dnn_metadata, security_context_status_metadata |
| run_003-pdu-request-metadata | run_003 | pdu_request_after_registration_candidate | imsi-208930000000001 | 20893cafe0000000002 | medium | amf_ue_context_metadata, guti_mapping_metadata, subscription_slice_dnn_metadata, recent_nf_discovery_metadata, security_context_status_metadata |
| run_003-ran-release-metadata | run_003 | ran_context_release_observed_candidate | imsi-208930000000001 | 20893cafe0000000002 | low | amf_ue_context_metadata, guti_mapping_metadata |

## Safety Note

This report proposes metadata-oriented candidates only. It does not suggest retaining raw NAS security keys or reusing a full security context without additional correctness and security checks.
