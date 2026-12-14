# Open5GS Digital Twin and AI Integration

An AI-provider-neutral digital-twin workspace for observing and safely
operating the Open5GS/UERANSIM lab.

The AI provider is intentionally undecided. The twin and its network-control
boundary should remain usable with different agents.

## Open5GS template files

This directory contains working copies of the template's `build-files`,
`compose-files`, `configs`, and `docs` directories, kept at the same relative
paths so the existing Compose and build instructions continue to work. These
are independent copies; changes here do not automatically update the parent
repository's template directories.

## Initial scope

The first increment models the services and dependencies of the template's
network-slicing Compose scenario and reports desired-versus-observed drift. A
read-only MCP server exposes the expected topology and Docker Compose runtime
status. It does not change the lab, inspect subscriber credentials, or connect
to a particular AI provider.

## Structure

- `docs/architecture.md` — components, trust boundaries, staged implementation
- `build-files/`, `compose-files/`, `configs/`, `docs/` — copied Open5GS
  template resources and scenarios
- `src/open5gs_digital_twin/` — provider-neutral twin domain model
- `src/open5gs_digital_twin/mcp_server.py` — read-only MCP tools
- `tests/` — standard-library unit tests
- `configs/network-slicing.json` — initial intended-state profile, aligned to
  the template's network-slicing scenario
- `pyproject.toml` — package metadata and MCP SDK dependency
- `results/` — repeatable experiment outputs

## Install and test

From this directory, with Python 3.12 or newer and Docker Compose v2:

```sh
python -m pip install -e .
python -m unittest discover -s tests -v
```

The profile paths are relative to this integration directory. To start the
network-slicing scenario from here, first configure `HOST_IP_ADDRESS` in
`build-files/open5gs.env` to the host/VM address required by your lab setup,
then run:

```bash
docker compose -f compose-files/network-slicing/docker-compose.yaml --env-file=build-files/open5gs.env up -d
```

Stop it with the same command and `down` instead of `up -d`. This starts the
copied lab configuration.

## MCP tools

Run the local stdio server from this directory:

```sh
python -m open5gs_digital_twin
```

It exposes two read-only tools:

- `get_expected_topology` — configured services, dependencies, and config
  references from the local network-slicing profile.
- `get_runtime_health` — observed container states from a fixed
  `docker compose ps` query. Unreported services are returned as `not_found`;
  Docker or Compose failures are surfaced as tool errors.

Configure an MCP-capable AI client to launch `python -m
open5gs_digital_twin` with this directory as its working directory. The server
uses stdio and does not expose write tools. A client-specific launch example can
be added once the chosen client is known.

## First end-to-end target

Observe a UE connectivity failure, identify the first failing layer, propose a
bounded fix, require operator approval, execute it through a narrow control
interface, and verify that the UE can pass traffic again. The current MCP
integration is the read-only starting point; action tools remain out of scope
until its observations are validated.

This is a software 5G lab twin. UERANSIM does not represent real radio
performance or propagation.
