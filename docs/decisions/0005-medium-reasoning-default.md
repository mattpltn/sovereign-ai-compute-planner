# 0005. Agent applications default to a medium reasoning model

**Status:** accepted, v0.9.23. **Step:** 3 and 6. **Data:** `data/catalogue/archetypes.yaml`, `hardware.yaml`. **Test:** `test_agents_default_to_medium_reasoning_v0923`.

## Problem
In Guatemala, GPU as a service cost far more than the API. The process and research agents used a ~670B model (class L) that needs 8 H200 per copy. Small countries lack the volume to fill that unit.

## Options
1. Keep the large model: the best answers, and a large fixed cost.
2. Default to a medium reasoning model (~120B mixture of experts, gpt-oss-120b class, class R) and keep the large model as a per-application choice.

## Decision
Option 2. Throughput for class R is measured on P0, P1 and P3 where benchmarks exist (S132), with the price from S131.

## Consequences
The default no longer proves that big GPUs are needed. It does not prove that the medium model is good enough for every task either: that needs a quality test on the client's tasks, which this tool cannot run.
