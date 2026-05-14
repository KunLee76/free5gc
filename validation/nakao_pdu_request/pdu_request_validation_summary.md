# PDU Request-Only Validation Summary

## 1. Goal

Validate that the AMF monitor records `PDU_SESSION_ESTABLISHMENT_REQUEST` during a real UERANSIM UE procedure.

## 2. Scope

- Request-only validation.
- No UPF.
- No `gtp5g`.
- No iptables or routing changes.
- No `run.sh`.
- Full PDU session success is not required.

## 3. Runtime Setup

Existing free5GC control-plane NFs and `nr-gnb` were kept running:

- NRF
- UDR
- UDM
- AUSF
- PCF
- AMF
- UERANSIM `nr-gnb`

The old registration-only `nr-ue` was stopped. A new `nr-ue` was started with the PDU request config:

```text
/home/kun/ssd2t/Nakao_lab_202605/UERANSIM/config/free5gc-nakao-ue-pdu-request.yaml
```

## 4. Result

Result: PASSED

`amf_event_trace.jsonl` contains `PDU_SESSION_ESTABLISHMENT_REQUEST`.

This confirms that the UE-originated PDU Session Establishment Request path reaches the AMF monitor insertion point before later SMF/NSSF-dependent processing.

## 5. Key Event

The key AMF monitor event was:

```json
{"timestamp":"2026-05-14T09:18:29.51669074Z","layer":"ue_procedure","event_type":"PDU_SESSION_ESTABLISHMENT_REQUEST","supi":"imsi-208930000000001","guti":"20893cafe0000000002","ran_ue_ngap_id":2,"amf_ue_ngap_id":2,"pdu_session_id":1,"procedure":"transport5GSMMessage","source_file":"internal/gmm/handler.go"}
```

Important fields:

- `event_type`: `PDU_SESSION_ESTABLISHMENT_REQUEST`
- `supi`: `imsi-208930000000001`
- `pdu_session_id`: `1`
- `procedure`: `transport5GSMMessage`

The preserved trace artifact is:

```text
/home/kun/ssd2t/Nakao_lab_202605/free5gc/validation/nakao_pdu_request/amf_event_trace.pdu_request.jsonl
```

## 6. Expected Failure After Monitor Event

After the monitor recorded `PDU_SESSION_ESTABLISHMENT_REQUEST`, AMF later failed with:

```text
AMF can not select an NSSF Instance by NRF
```

This happened after the monitor event was recorded, so the request-only validation still passed. The validation target was AMF-side request observation, not full PDU session establishment.

## 7. Known Issue

Running `rm -f amf_event_trace.jsonl` while AMF is running can cause AMF to keep writing to a deleted inode. In this run, AMF still held an open file descriptor to the deleted trace file.

Future runs should avoid deleting the trace while AMF is running. Prefer moving or copying existing traces before AMF starts, or stop AMF cleanly before deleting the active trace path.

## 8. Next Possible Step

Full PDU session validation would require NSSF/SMF and likely UPF/`gtp5g`.
