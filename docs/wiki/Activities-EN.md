# Activities

[🏠 Home](Home) · [🇧🇷 Português](Apontamentos-PT)

**Activities** (scenarios/findings) are the record of each executed test: what was
done, the outcome, the severity and the **evidence**.

![Activities](images/05-activities.png)

## What it shows

- The test's scenarios, organized by the framework navigation (OWASP Top 10 items
  or MITRE ATT&CK tactics/techniques).
- For each scenario: **name**, **severity** (Critical/High/Medium/Low/Info),
  **status** (success / with caveats / failure) and the **evidence** count.

## Evidence

Each activity accepts several evidence types:

- **Note** and **text** (e.g. HTTP request/response, log snippets).
- **Source code**.
- **Image** (PoC screenshots) with a thumbnail.
- **PDF** (embedded viewer in the report).

**Red Team** and **Blue/Purple Team** evidence are kept separate per team.

## How to use

1. In the test, pick a framework item and click to add a scenario.
2. Fill in name, description, severity, status and **recommendation**.
3. Attach evidence (text, image, PDF) and reorder as needed.
4. Set **dependencies** between scenarios when one requires another as a
   prerequisite.
