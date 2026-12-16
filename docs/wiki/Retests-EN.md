# Retests

[🏠 Home](Home) · [🇧🇷 Português](Retests-PT)

A **retest** re-validates findings after the client applies fixes, recording the
new status of each scenario and updated evidence.

![Retests](images/10-retests.png)

## What it shows

- The pentest's retests (name, responsible analyst, period).
- For each included scenario: the retest **status** — **Mitigated**, **Not
  fixed**, **Not reproducible** or **Pending**.
- Observations and retest-specific **evidence**.

Retest progress also feeds the **Remediation Tracker** on the test dashboard
(percentage remediated).

## How to use

1. In the test, open **Retests** and create a new retest (analyst and dates).
2. Add the scenarios to re-validate and set each one's status after verification.
3. Attach retest evidence. Generate a new **report** linked to the retest when
   needed (see [Reports](Reports-EN)).
