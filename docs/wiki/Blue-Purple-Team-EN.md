# Blue / Purple Team

[🏠 Home](Home) · [🇧🇷 Português](Blue-Purple-Team-PT)

On tests with **Blue Team** enabled (Red/Blue or Purple Team), SecMatrix records
the defensive side of the exercise: **detections** and **responses** for each
scenario executed by the Red Team.

The **test dashboard** consolidates everything into a **tools vs SIEM** view:
per-channel detection rate, a status comparison, **MTTD/MTTC**, true/false
positives and the **efficacy per detection tool**.

![Purple Team dashboard — consolidated detection (tools vs SIEM)](images/16-purple-dashboard.png)

The **detections** list breaks down the tool and SIEM status per scenario:

![Blue Team — detections](images/09-detections.png)

## What it shows

- **Status cards**: Blocked, Partially blocked, Not detected, Detected, Partially
  detected, Not applicable, Not integrated.
- A coverage bar (how many scenarios already have a Blue Team entry).
- Side navigation by **ATT&CK tactics**, with per-tactic counts.
- A list of scenarios with **severity**, the **tool** and **SIEM** status, and the
  detection-evidence count.

## Detection and response

For each scenario the Blue Team records:

- **Detection** — method (SIEM, EDR, IDS/IPS, WAF…), source, confidence level,
  tools involved and timestamps (detection/containment).
- **Response** — **containment → eradication → recovery** actions and the status
  (responding, contained, eradicated, recovered, closed).
- **Detection evidence** (e.g. a SIEM alert) and configurable **tactical
  positions** per test (SOC, NOC, Data Center…).

## How to use

1. On the test-type setup, enable **Blue Team**; add team members.
2. Open **Detections** in the test and record detection and response per scenario.
3. Use the status cards to assess the exercise's defensive coverage.
