---
name: sef-qualification
description: Qualify a named SEF requirement against an identified candidate and inspect retained observations before handoff.
---
Resolve the requirement with `sef trace <id>`. Compare the case oracle with the acceptance text and check the declared implementation inputs. A process can exit zero after skipping the intended work. Establish the positive marker only after observing the required result.

Run `sef verify --run --case <case>`, inspect the criterion row and read its receipt and log from `.sef/state`. Withhold the measured action or change a disposable input to challenge the oracle. Restore the input and retain a fresh passing run. Report the method, candidate scope, case and digest. Call out unmet live or human criteria.
