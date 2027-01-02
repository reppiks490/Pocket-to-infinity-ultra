# Archived design note

This proposal and [standalone HTML exploration](Pocket-Foundry-Prototype.html) document the ideas that preceded the integrated application. The live feature, setup and current verification status are in [Foundry](../../README.md) and [the run guide](../../FOUNDRY.md). The old mockup is preserved for reference only.
# Pocket to Infinity · Turn a finished job into a new tool

**Build a “Save as tool” action for Pocket.** After a successful project, choose which inputs should change next time, which checks must always pass and who can approve delivery. Pocket would turn the run into a versioned tool with a form, a test suite and a record of what produced each result. Other workflows could use that tool as a single step.

The first product I’d build this way is **Launch a workshop**. Its most useful feature would arrive the day after everything is ready, when the venue calls to cut capacity.

## Where Pocket stands today

In one test, “Build a sales dashboard” gave Pocket three CSV rows. Its proposed plan stopped after parsing the file and inferring the column types. It never scheduled a step to render the dashboard. In a separate test, explicitly calling `site.dashboard` with six prepared rows produced a working sortable HTML file.

That gap suggests a clear first improvement. Start with the promised deliverable and work backward until every required input has a source. For a dashboard, Pocket should identify the renderer, map the columns, reconcile the totals, open the file and check that sorting works. A missing mapping should trigger a specific question, such as “Which column contains revenue?”

The accompanying **Pocket Foundry** prototype lets you combine goals, save designs, compare feature budgets and inspect evidence offline. It includes captured Pocket outputs. The platform below is a proposed extension.

## One project, several connected decisions

Imagine a filmmaker preparing a paid workshop. You supply a venue agreement, booking export, production calendar, course outline and timed captions for a trailer. You want a launch page, a capacity forecast, a captioned preview package and a crew schedule.

Pocket would first show a decision table. The producer reports 218 bookings. The ticket office reports 184 paid tickets. Both figures could be accurate. Pocket should preserve the source passage, date and definition behind each figure. A forwarded copy of the ticket report adds no independent confirmation. Until someone reconciles the definitions, Pocket should withhold the public seat count while continuing caption work.

Once the organizer confirms 184 occupied seats in a 240-seat venue, the page can offer 56 places. A revised agreement drops capacity to 200. Pocket should immediately flag the old offer, calculate 16 remaining places and highlight the 40-seat reduction. It should refresh the sales projection and page draft, preserve the unchanged subtitle file and show the organizer exactly what needs approval again.

## Five changes inside Pocket

1. **Plan backward from the output.** Give each tool a contract covering input types, units, outputs, permissions and failure conditions. A booking count and a dollar amount may both be numbers. Their meanings prevent Pocket from connecting them to the wrong field. Distinguish tools available here, tools requiring a connection and capabilities that still need implementation.

2. **Let agents compete on a controlled trial.** One agent proposes a low-cost launch. Another optimizes for attendance. A third checks both against the same frozen inputs, deadline, budget and capacity rules. Run trials in isolation with simulated publishing and no spending. Eliminate invalid plans first. Show the remaining tradeoffs and identify the assumption most likely to change the recommendation.

3. **Track every dependency.** Record each step’s input revisions, tool version, settings, checks and output fingerprint. A click on “16 places available” should reveal the two source records and the subtraction. When a record changes, follow its dependencies to mark affected outputs stale. Keep the last verified version visible alongside the proposed replacement.

4. **Separate preparation from delivery.** Bind approval to the exact draft, audience, destination and cost. Editing any of those fields expires approval. If a publishing request times out, check the destination for a receipt before retrying. When status remains uncertain, stop and show the unresolved action. Restoring an earlier local version cannot recall a sent message.

5. **Package successful runs.** Replace private records with synthetic examples. Bundle the input form, dependency graph, pinned tool versions, test cases, required permissions and expected outputs. A recipient could inspect the pack and run its tests offline before connecting their own services. Credentials and prior approvals stay behind.

## What makes the next project easier

Save the verified seat calculation as **Available places**. Reuse it in workshop launches, tour scheduling and membership events. A correction to how refunds count becomes a candidate update to one tool. Replay it against historical examples and unseen edge cases, show every changed result and let each project owner adopt the revision or keep the previous version.

## Build order and release tests

| Milestone | Demonstration required before moving on |
|---|---|
| Complete one job | Supply the original three sales rows. Produce a sortable dashboard totaling 480. Remove the sales column and confirm Pocket asks for a mapping. |
| Replan one change | Change venue capacity from 240 to 200. Verify 16 remaining places, unchanged caption bytes and expired page approval. Drop capacity below 184 and require an oversold warning. |
| Promote one tool | Import the pack into a clean workspace with no credentials. Replay the examples, reject a deliberately broken refund calculation and restore the previous version. |
| Connect one destination | Use a test destination that accepts a publication but drops the response. Verify exactly one publication and a reconciled receipt. |

The strongest measure of progress is **how many new projects can reuse a verified result without repeating the original work**. Track that alongside incorrect releases, unnecessary reruns and the time people spend resolving exceptions.
