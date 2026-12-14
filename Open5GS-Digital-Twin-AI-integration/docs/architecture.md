# Digital-twin architecture

## Goal

Build an AI overseer around the Open5GS and UERANSIM lab. The twin maintains a
time-aware view of intended and observed network state; the AI interprets that
view and requests actions through a controlled interface. The AI must not have
direct shell, Docker, database, or configuration-file access.

## Component flow

```text
Open5GS / MongoDB / UERANSIM
             |
             v
Collectors and active probes
             |
             v
Twin state: intended + observed + provenance + timestamps
             |
             v
Read-only query and diagnosis tools
             |
             v
AI agent (provider undecided)
             |
             v
Policy / approval / audit boundary
             |
             v
Narrow action tools -> network -> post-action verification
```

## State and observability

Keep configuration intent separate from runtime observations. Every observation
should identify its source and collection time; stale or missing data must not
be presented as healthy data. The initial desired-state profile mirrors the
template's `network-slicing` Compose scenario: Open5GS services `nrf`, `ausf`,
`udm`, `udr`, `nssf`, `bsf`, `pcf`, `amf`, `smf1`/`smf2`, and `upf1`/`upf2`,
plus `db`, `gnb`, `ue1`, `ue2`, and `webui`. It records the Compose dependencies
and references the original YAML files rather than maintaining copies.

Next, enrich observations with subscriber and slice assignments, PDU sessions,
and KPI measurements. Do not copy subscriber authentication keys into the twin
profile or expose them to the agent.

Use both passive observations (status, logs, metrics, configuration) and active
probes (for example UE registration and ping). A healthy process alone does not
prove that a UE has working user-plane connectivity.

## Control boundary

Expose typed, task-specific operations rather than arbitrary commands. Start
with read-only tools such as:

- `get_network_health`
- `diagnose_ue`
- `get_nf_logs`
- `compare_intended_observed_state`
- `run_connectivity_test`

Only add write tools after the read path is trustworthy. Writes must be
allowlisted, logged, preceded by backups when changing configuration, and
approved by an operator when disruptive. Every action needs an explicit
postcondition and verification step. The policy layer—not the AI—enforces these
rules.

An MCP server is a suitable protocol boundary, but its implementation should
not depend on a particular model vendor. The agent can be replaced without
changing collectors, the twin model, or policy enforcement.

## Delivery plan

1. **Model and baseline:** define the network entities and desired/observed
   state; collect a baseline from the existing lab.
2. **Read-only twin:** implement collectors for NF health, logs, UE state,
   sessions, and connectivity; timestamp and validate observations.
3. **Diagnosis:** implement UE connectivity diagnosis and deterministic fault
   scenarios. Record ground truth so diagnoses can be evaluated.
4. **Agent integration:** connect an AI agent through the existing read-only
   MCP tools. Compare candidate providers against the same tasks and evidence.
5. **Guarded actions:** add a minimal allowlist, approvals, backups, audit log,
   and post-action verification. Keep autonomous recovery out of scope until
   safety and diagnosis are measured.

## Initial success criteria

- Missing, stopped, failed, and unexpected network functions are distinguished
  from healthy functions.
- Observed state includes collection time and source.
- A controlled UE fault is detected and localized to the first failing step.
- The AI explains its evidence and proposes actions without directly operating
  the host.
- No write is possible without passing the policy boundary.
- A recovery is counted as successful only after a connectivity test passes.

## Limitations

The copied template provides Open5GS, UERANSIM, Docker Compose scenarios, and
configuration files. Its AMF metrics example is commented out, and
Prometheus/Grafana and the MCP controller described in its milestone are
proposals, not assumed pre-existing integrations. The first MCP runtime
observation uses Docker Compose container state only; it is not yet a full
telemetry collector and does not establish UE registration or user-plane
connectivity. Verify further telemetry endpoints and status interfaces before
adding collectors. The template directories here are working copies, not
automatically synchronized with the parent repository.
