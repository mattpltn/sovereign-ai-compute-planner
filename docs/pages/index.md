# Sovereign AI Compute Planner: documentation

This site documents how the planner turns a list of AI applications into a 10-year cost for four ways of delivering them: **API**, **GPU rental**, **owning servers in a colocation data centre**, and **owning servers in the government's own data centre**. It is a planning-grade estimate to open a conversation, not an engineering design or a procurement specification.

The documentation is built from the same files as the app: the method text, the catalogue of defaults and sources, and the engine itself. The worked numbers are computed when the site is built, so they cannot disagree with the tool.

<div class="online-only" markdown="0">
<a class="md-button md-button--primary" href="sovereign-ai-compute-planner-docs.zip" download>Download for offline reading (zip)</a>
</div>

Unzip it and open `index.html` in a web browser. It needs no connection, and search works. The copy states its version and date, so check the online site if you need the latest.

## How to review it

There are three ways in, depending on what you want to check.

**Follow one portfolio from start to finish.** Read the [worked example](worked-example.md). It takes the default portfolio for {{EXAMPLE_NAME}} (frozen on {{EXAMPLE_DATE}}) through every step, from requests per day to the ranking of the four options. Each step page repeats its part of the example next to the formula and the assumptions of that step.

**Challenge an assumption.** Open the [assumptions register](assumptions.md). Every default is listed with its value, its source, its confidence and what happens to each option's total when it moves by 20%. Start with the ones marked Low or Not stated. A CSV copy is in [assumptions.csv](assumptions.csv).

**Understand why a choice was made.** The [decision log](decisions/index.md) records the problem, the options and the reason for each choice that was argued, including the ones that are still open after review.

## The calculation in eight steps

{{STEPS}}

Every step page has the same layout: the question, the inputs and output, the formula, the code and tests that implement it, the worked example, the assumptions used, the known limits and open points, and the method text.

## What the figures are and are not

They are good for comparing options, sizing the order of magnitude of an investment and showing which applications drive the cost. They are not procurement quantities, budget lines or quotes. Before any commitment, replace the defaults with the client's own data: pilot logs, vendor quotes and a site assessment.

## How this documentation stays correct

- The method is written once, in `docs/methodology_text.md`. `docs/METHODOLOGY.md` (the single-file version) and this site are both generated from it.
- Tables of defaults, hardware, application types and sources are generated from the catalogue, so a changed default changes the documentation.
- The worked example and the sensitivity columns run the engine. A change to the engine that moves a number changes the page, and the test pipeline fails until the pages are rebuilt.
- Every code and test reference on a step page is checked to still exist.

Each release is listed in the [changelog](changelog.md).
