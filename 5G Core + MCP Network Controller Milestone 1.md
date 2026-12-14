# 5G Core + MCP Network Controller: Milestone 1

Requirements, use cases and conceptual architecture · Team M1–M4 · 14 December 2026

## 1. Introduction and goals

This project builds a working 5G standalone (SA) core with simulated base stations and phones, and an AI agent that monitors and controls it. The agent (Claude) reaches the network only through the tools of a Model Context Protocol (MCP) server, where guardrails are enforced and every call is logged.

This document defines the conceptual architecture: eight use cases, the system components and interfaces, the AI workflow, the target autonomy level of each use case and the system requirements. Our overall target is autonomy level L3–L4.

In scope are a single-VM lab, the Open5GS core functions, UERANSIM gNBs and UEs, and 81 MCP tools in 16 domains. Real radio hardware, roaming and production deployment are out of scope.

## 2. System components and interfaces

### 2.1 Components

| Component | Technology | Role |
| --- | --- | --- |
| Host | Ubuntu 26.04 VM in VirtualBox (4+ vCPU, 8 GB RAM, 40 GB disk) | Identical lab environment for every member |
| 5G core | Open5GS: AMF, SMF, UPF, NRF, AUSF, UDM, UDR, PCF, NSSF, BSF | Control and user plane of the 5G SA core |
| Subscriber database | MongoDB with the Open5GS WebUI | SIM profiles, slices and QoS |
| RAN and UE simulator | UERANSIM (nr-gnb, nr-ue, nr-cli) | Simulated gNBs and UEs |
| Metrics | Prometheus, optionally Grafana | KPIs from AMF, SMF and UPF |
| MCP server (controller) | Python 3.12, official MCP SDK (FastMCP) | Typed tools, guardrails, backups, audit log |
| AI agent | Claude Desktop or Claude Code (interactive); Claude Agent SDK (autonomous) | Reasons about the network and calls tools |
| Test tools | ping, iperf3, curl over uesimtun0; MCP Inspector | End-to-end and tool verification |

### 2.2 Architecture

Figure 1 shows the conceptual architecture. The simulated gNB reaches the AMF for signalling (N2) and the UPF for user data (N3). The agent never touches the network directly: every action passes through an MCP tool.

&#91;embedded content: Figure 1 · conceptual architecture\]

### 2.3 Management and control interfaces

| ID | Between | Protocol | Carries |
| --- | --- | --- | --- |
| I1 | Operator and AI agent | Chat and approval prompts | Goals, questions, approvals, reports |
| I2 | AI agent and MCP server | MCP (JSON-RPC over stdio or HTTP) | Tool calls, resources, prompts |
| I3 | MCP server and network functions | systemctl, journalctl, YAML files | Lifecycle, logs, configuration |
| I4 | MCP server and NRF | SBI (HTTP/2 REST) | NF discovery and profiles |
| I5 | MCP server and MongoDB | MongoDB driver | Subscribers, QoS, slice assignments |
| I6 | MCP server and UERANSIM | nr-cli and process control | gNB and UE control and state |
| I7 | MCP server and Prometheus | HTTP API (PromQL) | KPIs and counters |

### 2.4 3GPP reference points in the lab

| Reference point | Between | Protocol | How the agent observes it |
| --- | --- | --- | --- |
| N1 | UE and AMF | NAS (carried over N2) | AMF logs, decoded captures |
| N2 | gNB and AMF | NGAP over SCTP | Packet capture, AMF logs |
| N3 | gNB and UPF | GTP-U over UDP | Packet capture, UPF counters |
| N4 | SMF and UPF | PFCP over UDP | Packet capture, SMF and UPF logs |
| N6 | UPF and data network | IP | Ping and throughput tests, NAT and route checks |
| SBI | Core control-plane functions | HTTP/2 | NRF queries, packet capture |

## 3. Use-case specification

| ID | Use case | Operation area | Target autonomy |
| --- | --- | --- | --- |
| UC1 | Zero-touch core deployment | Deployment | L3 |
| UC2 | Subscriber onboarding | Configuration | L4 |
| UC3 | Network slice provisioning | Configuration | L3 |
| UC4 | Continuous health monitoring | Monitoring | L4 |
| UC5 | UE connectivity fault diagnosis | Diagnosis | L3 |
| UC6 | NF failure self-healing | Diagnosis and recovery | L4 |
| UC7 | QoS and throughput optimisation | Optimisation | L3 |
| UC8 | Configuration drift and safe rollback | Configuration | L4 |

### UC1: Zero-touch core deployment

Trigger: the operator says “deploy the core”. Precondition: setup.sh has installed Open5GS, MongoDB, UERANSIM and the MCP server.

1. Read the state of every NF and the current PLMN and TAC.
2. Propose the configuration changes and wait for approval.
3. Back up, validate and apply the configuration.
4. Start the NFs, NRF first.
5. Start a gNB and verify core health.

Tools: list\_network\_functions, get\_tai\_plmn\_config, update\_nf\_config, start\_nf, start\_gnb, list\_registered\_nfs, check\_core\_health.

Network functions and procedures: all NFs; NF registration with the NRF (TS 29.510), NG Setup (TS 38.413).

Success criteria: all NFs are running and registered in the NRF, and the gNB completes NG Setup with no manual command.

### UC2: Subscriber onboarding

Trigger: a request such as “add 10 users on slice 2”. Preconditions: the core is healthy and the slice exists.

1. Validate the IMSI range, slice and DNN, and check for duplicates.
2. Create the subscribers.
3. Start a test UE for one of the new IMSIs.
4. Check registration and the PDU session.
5. Ping through the UE tunnel and report the result.

Tools: list\_subscribers, list\_slices, bulk\_add\_subscribers, start\_ue, list\_pdu\_sessions, run\_ping\_test.

Network functions and procedures: UDM, UDR, AUSF, AMF, SMF, UPF; 5G AKA (TS 33.501), Registration and PDU Session Establishment (TS 23.502, 4.2.2.2 and 4.3.2.2).

Success criteria: all requested subscribers exist with the right slice and DNN, and the test UE registers and pings successfully.

### UC3: Network slice provisioning

Trigger: an intent such as “create a low-latency slice for IoT”. Precondition: the core is healthy.

1. Derive SST, SD, DNN and QoS values from the intent.
2. Present the plan and wait for approval.
3. Back up and apply the slice configuration on NSSF, AMF and SMF.
4. Assign a test subscriber and set its QoS.
5. Register a UE that requests the slice and report what was granted.

Tools: list\_slices, create\_slice, assign\_subscriber\_slice, set\_subscriber\_qos, test\_slice\_selection, rollback\_config.

Network functions and procedures: NSSF, AMF, SMF, UPF, UDM, PCF; network slice selection (TS 23.501, 5.15), Registration and PDU Session Establishment.

Success criteria: the test UE is granted the requested S-NSSAI, gets an IP address in the right DNN, and existing slices keep working.

### UC4: Continuous health monitoring

Trigger: a schedule, every 5 minutes. Precondition: Prometheus is collecting metrics.

1. Collect NF states, KPIs and alarms.
2. Compare them with the thresholds.
3. Summarise health and flag deviations.
4. Hand a fault to UC5 or UC6.

Tools: network\_health\_report, get\_kpi\_report, get\_alarms, get\_metrics, check\_core\_health.

Network functions and procedures: all NFs; registration and session success rates, active UEs and throughput.

Success criteria: a report is produced on every cycle and an injected fault appears in the next report. This use case changes nothing in the network.

### UC5: UE connectivity fault diagnosis

Trigger: an alarm, or “the UE cannot connect”. Precondition: the affected IMSI is known or can be identified from the logs.

1. Check the subscriber profile and keys.
2. Check the gNB connection and UE registration.
3. Check the PDU session.
4. Check NAT, routing and ping.
5. Stop at the first failing step, collect logs or a capture, and state the root cause.
6. Propose a fix, apply it after approval and test again.

Tools: diagnose\_ue, diagnose\_gnb, verify\_subscriber\_keys, get\_auth\_events, get\_nf\_logs, check\_nat\_routing, capture\_packets, decode\_capture, update\_subscriber.

Network functions and procedures: AMF, AUSF, UDM, UDR, SMF, UPF; NG Setup, 5G AKA, Registration, PDU Session Establishment.

Success criteria: the root cause matches the injected fault, and after the approved fix the UE pings successfully.

### UC6: NF failure self-healing

Trigger: an NF-down alarm. Precondition: autonomous mode is enabled.

1. Confirm which NF is down and read its last errors.
2. Restart the failed NFs in dependency order, NRF first.
3. Check NRF registration and core health.
4. Verify that the UEs reconnect and pass traffic.
5. If recovery fails twice, stop and escalate to the operator.

Tools: get\_alarms, get\_nf\_status, auto\_recover, restart\_nf, check\_core\_health, list\_registered\_ues, run\_ping\_test.

Network functions and procedures: any NF; NF registration with the NRF, followed by UE Registration and PDU Session Establishment where needed.

Success criteria: core health is restored and the previously connected UEs pass traffic, without a human command.

### UC7: QoS and throughput optimisation

Trigger: throughput falls below its target. Precondition: an iperf3 server is reachable through the UPF.

1. Measure uplink and downlink throughput.
2. Compare the result with the configured AMBR and 5QI.
3. Propose a new AMBR or 5QI and wait for approval.
4. Apply it and re-establish the PDU session so the new profile takes effect.
5. Measure again and restore the old values if the result is worse.

Tools: run\_throughput\_test, get\_subscriber\_qos, set\_subscriber\_qos, release\_pdu\_session, establish\_pdu\_session, verify\_qos\_enforcement.

Network functions and procedures: PCF, UDM, SMF, UPF; 5G QoS model (TS 23.501, 5.7), PDU Session Release and Establishment (TS 23.502).

Success criteria: measured throughput reaches the target without exceeding the configured AMBR, with before and after values reported.

### UC8: Configuration drift and safe rollback

Trigger: a KPI drop or NF failure after a configuration change. Precondition: a backup of the last known good configuration exists.

1. Compare the current configuration with the backup.
2. Validate both and identify the change that caused the problem.
3. Restore the backup and restart the affected NF.
4. Verify NF health and KPIs, and report the difference.

Tools: diff\_config, validate\_config, rollback\_config, restart\_nf, check\_core\_health, get\_kpi\_report.

Network functions and procedures: the NF whose configuration changed; NF registration with the NRF.

Success criteria: the faulty change is reverted, the NF starts and KPIs return to their earlier values.

## 4. AI workflow specification

### 4.1 Operating modes

In interactive mode the operator chats with Claude Desktop, which calls the MCP tools. In autonomous mode an agent loop built with the Claude Agent SDK starts from alarms or a schedule, with no chat needed.

### 4.2 Closed loop

| Phase | What the agent does | Typical tools | Human involvement |
| --- | --- | --- | --- |
| Observe | Collects status, metrics and logs | get\_alarms, get\_metrics, get\_nf\_logs | None |
| Diagnose | Reasons over the data and runbooks to find the cause | diagnose\_ue, diagnose\_gnb, diff\_config | None |
| Decide | Chooses a plan and checks it against the guardrails | MCP prompts and resources | Approval of risky writes (L3) |
| Act | Backs up configuration and executes the plan | Write tools | None once approved |
| Verify | Measures again; rolls back or escalates if not fixed | check\_core\_health, run\_ping\_test, rollback\_config | Takes over on escalation |

### 4.3 Guardrails and approval

- The server starts in read-only mode. Writing requires switching to lab-write mode with set\_server\_mode, which only the operator may do.
- A write is risky if it can interrupt service or remove data: stopping or restarting an NF, changing NF configuration, deleting or barring subscribers, deleting a slice, or changing security algorithms.
- At L3, every risky write waits for explicit operator approval.
- At L4, the operator approves in advance a list of write tools for each use case. Any other write still asks.
- Configuration is backed up before every change, and every call is written to the audit log with time, arguments and result.
- inject\_fault is used only by the test harness in the lab, never by the agent on its own.

| L4 use case | Pre-approved write tools |
| --- | --- |
| UC2 | add\_subscriber, bulk\_add\_subscribers, start\_ue |
| UC4 | None (read-only) |
| UC6 | auto\_recover, start\_nf, restart\_nf |
| UC8 | rollback\_config, restart\_nf |

### 4.4 Knowledge available to the agent

Runbooks and 3GPP notes are exposed as MCP resources, together with network://topology, network://configs/{nf}, network://subscribers and network://kpis. MCP prompts describe ready-made workflows: onboard\_subscriber, troubleshoot\_ue, create\_slice\_wizard and daily\_health\_check. Secret values such as subscriber K and OPc should be masked in resources and logs.

## 5. Autonomy targets

The scale is adapted from the TM Forum autonomous networks levels.

| Level | Meaning |
| --- | --- |
| L0 | Manual operation |
| L1 | Agent suggests, human acts |
| L2 | Agent acts after approval of each step |
| L3 | Agent acts alone; a human approves risky writes |
| L4 | Agent acts and verifies alone within guardrails |
| L5 | Fully autonomous |

| Use case | Target | Human role | Reason |
| --- | --- | --- | --- |
| UC1 Deployment | L3 | Approves configuration changes | A wrong PLMN or TAC breaks the whole network |
| UC2 Onboarding | L4 | Gives the request | Additive change that is easy to verify |
| UC3 Slicing | L3 | Approves the slice plan | Changes and restarts several NFs |
| UC4 Monitoring | L4 | Reads reports | Read-only |
| UC5 Diagnosis | L3 | Approves the fix | Root cause may be uncertain |
| UC6 Self-healing | L4 | Handles escalations | Bounded actions and fast recovery matters |
| UC7 Optimisation | L3 | Approves QoS changes | Changes the service a subscriber receives |
| UC8 Rollback | L4 | Reviews the report | Returns to a known good state |

L5 is not targeted, because the operator still sets goals, enables write mode and handles failures.

## 6. Requirements

### 6.1 Functional requirements

| ID | The system shall | Use cases |
| --- | --- | --- |
| FR-01 | Start, stop, restart and report the state of each NF | UC1, UC6 |
| FR-02 | Read, validate, change, compare and restore NF configuration | UC1, UC3, UC8 |
| FR-03 | Create, read, update and delete subscribers, singly and in bulk | UC2 |
| FR-04 | Create slices and assign them to subscribers | UC3 |
| FR-05 | Control simulated gNBs and UEs and their PDU sessions | UC1, UC2, UC5 |
| FR-06 | Collect KPIs, logs and alarms and produce a health report | UC4, UC6 |
| FR-07 | Diagnose UE and gNB failures and name the first failing step | UC5 |
| FR-08 | Detect a failed NF and recover it in dependency order | UC6 |
| FR-09 | Measure throughput and latency and change subscriber QoS | UC7 |
| FR-10 | Run the agent both interactively and from alarms or schedules | All |
| FR-11 | Run repeatable, scripted test scenarios | All |

### 6.2 Non-functional requirements

Response-time values are proposals to be confirmed by measurement.

| ID | Category | Requirement |
| --- | --- | --- |
| NFR-01 | Safety | 100% of unsafe or unapproved write actions are blocked |
| NFR-02 | Safety | Every configuration change is preceded by a backup |
| NFR-03 | Response time | A status read returns within 5 seconds, excluding traffic tests and captures |
| NFR-04 | Response time | An NF failure is detected within 60 seconds and recovered within 3 minutes |
| NFR-05 | Reliability | At least 90% of use-case runs succeed |
| NFR-06 | Reliability | At least 80% of injected faults receive the correct root cause |
| NFR-07 | Autonomy | At most 1 human intervention per task at L3, none at L4 |
| NFR-08 | Auditability | Every tool call is logged with time, arguments and result |
| NFR-09 | Reproducibility | setup.sh builds the system on a clean VM in under 30 minutes |

## 7. Assumptions, risks and next steps

- We assume the course's “Open5G” means Open5GS. A requirement for OpenAirInterface or free5GC would change the core installation, not the MCP design.
- Metric targets still need the professor's confirmation.
- UC7 depends on the UPF actually enforcing session AMBR. We will test this early with the installed Open5GS version.
- The radio access network is simulated, so results say nothing about real radio performance.
- Laptop memory may limit the number of UEs; the core can run on the strongest machine if needed.

Milestone 2 (by 27 December 2026) turns this concept into working prototypes, demonstrated end to end on UC2, UC4, UC5 and UC6.
