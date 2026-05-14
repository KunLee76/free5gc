# Registration-Only Validation Summary

## 1. Goal

This validation verifies the AMF-side UE procedure and context lifecycle monitor using free5GC AMF and UERANSIM. The main target is to confirm that a registration-only UE flow produces AMF monitor events in `amf_event_trace.jsonl`.

## 2. Environment

- free5GC control-plane NFs used: NRF, UDR, UDM, AUSF, PCF, AMF
- UERANSIM components used: nr-gnb, nr-ue
- AMF monitor branch: `amf_monitor`
- UERANSIM gNB config:
  `/home/kun/ssd2t/Nakao_lab_202605/UERANSIM/config/free5gc-nakao-gnb.yaml`
- UERANSIM UE config:
  `/home/kun/ssd2t/Nakao_lab_202605/UERANSIM/config/free5gc-nakao-ue.yaml`
- Log directory:
  `/home/kun/ssd2t/Nakao_lab_202605/free5gc/log/nakao_registration/`

Running processes observed during artifact collection:

```text
3831122 ./bin/nrf -c ./config/nrfcfg.yaml -l ./log/nakao_registration/nrf.log
3834335 ./bin/udr -c ./config/udrcfg.yaml -l ./log/nakao_registration/udr.log
3835520 ./bin/udm -c ./config/udmcfg.yaml -l ./log/nakao_registration/udm.log
3836675 ./bin/ausf -c ./config/ausfcfg.yaml -l ./log/nakao_registration/ausf.log
3837740 ./bin/pcf -c ./config/pcfcfg.yaml -l ./log/nakao_registration/pcf.log
3839632 ./bin/amf -c ./config/amfcfg.yaml -l ./log/nakao_registration/amf.log
3996725 ./build/nr-gnb -c ./config/free5gc-nakao-gnb.yaml
4032372 ./build/nr-ue -c ./config/free5gc-nakao-ue.yaml
```

## 3. Validation Scope

- This is registration-only validation.
- The UE config uses `sessions: []`.
- No PDU session establishment was attempted.
- UPF was not started.
- `gtp5g` was not installed, modified, or used.
- `run.sh` was not executed.

## 4. Runtime Result

## Validation Result

Result: PASSED

The monitor successfully generated structured AMF-side event traces during a real UERANSIM registration-only procedure.

- free5GC control-plane NFs started successfully: NRF, UDR, UDM, AUSF, PCF, AMF.
- `nr-gnb` connected to AMF at `127.0.0.18:38412`.
- NG Setup succeeded.
- `nr-ue` completed initial registration.
- UE reached `MM-REGISTERED/NORMAL-SERVICE`.
- AMF generated `amf_event_trace.jsonl`.

Important runtime log observations:

```text
nr-gnb: NG Setup procedure is successful
nr-ue: Initial Registration is successful
nr-ue: UE switches to state [MM-REGISTERED/NORMAL-SERVICE]
AMF: Handle Registration Complete
AMF: Handle event[ContextSetup Success], transition from [ContextSetup] to [Registered]
```

## 5. Event Trace Result

Trace path:

```text
/home/kun/ssd2t/Nakao_lab_202605/free5gc/amf_event_trace.jsonl
```

Number of events:

```text
10
```

Observed event sequence:

1. RAN_UE_CONTEXT_CREATE
2. NGAP_INITIAL_UE_MESSAGE
3. AMF_UE_CONTEXT_CREATE
4. GUTI_ASSOCIATED
5. REGISTRATION_REQUEST
6. NGAP_UPLINK_NAS_TRANSPORT
7. NGAP_UPLINK_NAS_TRANSPORT
8. SUPI_ASSOCIATED
9. NGAP_UPLINK_NAS_TRANSPORT
10. REGISTRATION_COMPLETE

Compact readable trace:

```jsonl
{"timestamp":"2026-05-14T07:56:50.776461495Z","layer":"context_lifecycle","event_type":"RAN_UE_CONTEXT_CREATE","supi":null,"guti":null,"ran_ue_ngap_id":1,"amf_ue_ngap_id":1,"procedure":"AmfRan.NewRanUe"}
{"timestamp":"2026-05-14T07:56:50.776560244Z","layer":"ngap_ingress","event_type":"NGAP_INITIAL_UE_MESSAGE","supi":null,"guti":null,"ran_ue_ngap_id":1,"amf_ue_ngap_id":1,"procedure":"handleInitialUEMessageMain"}
{"timestamp":"2026-05-14T07:56:50.776632892Z","layer":"context_lifecycle","event_type":"AMF_UE_CONTEXT_CREATE","supi":null,"guti":null,"ran_ue_ngap_id":null,"amf_ue_ngap_id":null,"procedure":"AMFContext.NewAmfUe"}
{"timestamp":"2026-05-14T07:56:50.77663993Z","layer":"context_lifecycle","event_type":"GUTI_ASSOCIATED","supi":null,"guti":"20893cafe0000000001","ran_ue_ngap_id":null,"amf_ue_ngap_id":null,"procedure":"AMFContext.AllocateGutiToUe"}
{"timestamp":"2026-05-14T07:56:50.77669157Z","layer":"ue_procedure","event_type":"REGISTRATION_REQUEST","supi":null,"guti":"20893cafe0000000001","ran_ue_ngap_id":1,"amf_ue_ngap_id":1,"procedure":"HandleRegistrationRequest"}
{"timestamp":"2026-05-14T07:56:50.804074878Z","layer":"ngap_ingress","event_type":"NGAP_UPLINK_NAS_TRANSPORT","supi":null,"guti":"20893cafe0000000001","ran_ue_ngap_id":1,"amf_ue_ngap_id":1,"procedure":"handleUplinkNASTransportMain"}
{"timestamp":"2026-05-14T07:56:50.8173035Z","layer":"ngap_ingress","event_type":"NGAP_UPLINK_NAS_TRANSPORT","supi":"imsi-208930000000001","guti":"20893cafe0000000001","ran_ue_ngap_id":1,"amf_ue_ngap_id":1,"procedure":"handleUplinkNASTransportMain"}
{"timestamp":"2026-05-14T07:56:50.898560799Z","layer":"context_lifecycle","event_type":"SUPI_ASSOCIATED","supi":"imsi-208930000000001","guti":"20893cafe0000000001","ran_ue_ngap_id":null,"amf_ue_ngap_id":null,"procedure":"AMFContext.AddAmfUeToUePool"}
{"timestamp":"2026-05-14T07:56:51.100378283Z","layer":"ngap_ingress","event_type":"NGAP_UPLINK_NAS_TRANSPORT","supi":"imsi-208930000000001","guti":"20893cafe0000000001","ran_ue_ngap_id":1,"amf_ue_ngap_id":1,"procedure":"handleUplinkNASTransportMain"}
{"timestamp":"2026-05-14T07:56:51.10044537Z","layer":"ue_procedure","event_type":"REGISTRATION_COMPLETE","supi":"imsi-208930000000001","guti":"20893cafe0000000001","ran_ue_ngap_id":1,"amf_ue_ngap_id":1,"procedure":"HandleRegistrationComplete"}
```

Note: `jq` was not available in this environment, so the event sequence and compact readable trace were generated with Python's JSON parser using the same selected fields.

## 6. Interpretation

The `context_lifecycle` events show RAN UE and AMF UE context creation and identifier association. In this run, the monitor captured RAN UE context creation, AMF UE context creation, GUTI association, and SUPI association.

The `ngap_ingress` events show NGAP/NAS messages entering AMF. The registration flow begins with `NGAP_INITIAL_UE_MESSAGE`, followed by multiple `NGAP_UPLINK_NAS_TRANSPORT` events for later NAS messages.

The `ue_procedure` events show AMF-side registration procedure milestones. The trace includes `REGISTRATION_REQUEST` and `REGISTRATION_COMPLETE`, matching the successful registration logs.

SUPI appears only after SUPI association. Early events therefore rely on RAN UE NGAP ID, AMF UE NGAP ID, and GUTI until the SUPI is known.

## 7. Known Limitations

- `PDU_SESSION_ESTABLISHMENT_REQUEST` was not validated yet because the UE config uses `sessions: []`.
- This is expected behavior for the registration-only stage, because the UE configuration intentionally disables PDU session requests.
- SMF/UPF dataplane was not used.
- UPF and `gtp5g` were not validated.
- This validation only proves registration-related AMF monitor events.

## 8. Next Step

- Preserve the current logs and trace before changing the runtime setup.
- Optionally stop processes cleanly after saving artifacts.
- Next validation target: PDU session establishment request, likely requiring SMF and possibly UPF/`gtp5g` depending on the chosen scope.
