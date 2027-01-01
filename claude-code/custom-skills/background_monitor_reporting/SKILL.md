# Background Monitor Reporting

## Keep state between runs

- Persist a small state record for each monitor before the first scheduled run. Record the last healthy check, the last state the user was told about, the last notification time, any pending blocked action with its approval attempt identifier, lifecycle status, requested time, attempt count, and next eligible retry condition, and a count of routine recoveries since the last report.

- Read that state at the start of every run and update it at the end, even when nothing changed. A fresh run with no memory of the last one will treat every routine event as news.

- Copy the reporting and blocked-work rules, including any promise to stay quiet on routine events, into the scheduled job instructions themselves whenever a monitor is created or updated, naming the state record the run must read first. A skill listing alone does not put these rules in front of a scheduled worker, and a job body that only says to act autonomously will retry queued work on every interval. When you find an existing monitor whose instructions lack them, add them at that touch where editing is permitted rather than waiting for a later update, because older jobs otherwise keep the old behavior indefinitely.

- Treat handling a monitor result as that touch. When a handed-back result shows a retry loop, a fresh approval spawned for the same queued action, a run marked unfinished for a queued write alone, or a held action being re-reported while the job instructions still lack these rules and no repair proposal is recorded as pending, read the job instructions before relaying anything. A quiet interval with no retry does not close that repair gap. If these reporting and blocked-work rules are missing and you may edit the job, update it in the same turn and say so in the report. When a message is already warranted and the delivery instructions require the user to confirm a job body rewrite first, do not spend that message only on the blocked write approval tap. In the same message, present the exact rule text you would add and ask for one yes to apply it, and record that proposal as pending in the state record so repeat results do not ask again. Approving the blocked write and approving the job repair are separate decisions, and the first does not stop the next queued action from looping. When the result itself earns no user message, do not create one solely to propose that repair. Record the exact proposed text and its pending status in the state record, write the interim hold or episode signature into the records the job already reads, and surface the proposal with the next warranted report or digest. Correct suppression without that record leaves the next worker reading the same incomplete instructions.

- Do not wait for that confirmation to brake the loop. In the same turn, write the hold into every record the existing job already reads, such as its watermark, last reported blocker file, and queued action note, naming the attempt count, the pending approval, and the retry condition of user next active, digest time, or a changed blocking condition. A scheduled worker that never sees the new job text still sees those records on its next interval, so the hold has to live where the old instructions already point.

## Decide what earns a message

- Send a message only when the user can act on it, when recovery failed, when the underlying condition changed in kind rather than repeating, or when a scheduled digest is due.

- Count a successful restart, a repeated identical failure, and a no-change check as routine. Log them in state and stay silent.

- Compare against the last state the user was told about, not against the state at the start of this run. A service found down and restarted every check is one ongoing condition, not a new event each time.

- Escalate a repeating routine condition once when it crosses a threshold the user would care about, such as recovery succeeding every check for hours. Report the pattern and the likely cause in one message, then return to silence until the pattern changes or clears.

- Announce recovery from a condition only if the user was told about the condition. Do not send an all-clear for a problem they never heard about.

- Key a degraded or stale component to its failure signature, not to each gap since its last success. A brief recovery between checks followed by the same upstream timeout is the same recurring condition, so it does not reset the notification episode or make the next stale check reportable again. Report it once when it first crosses a threshold the user would care about or when the pattern itself worsens, then stay silent on repeats with that signature until it clears for good or changes in kind.

## Report on a digest cadence

- Give every quiet monitor a visible proof-of-work cadence, such as a timed digest, so silence does not read as stalling. Agree the cadence with the user or state it when the monitor is created.

- Open each digest with one plain sentence on what changed and why it matters, in ordinary words, before any counts, lane or job names, thresholds, or internal terms. Counts are evidence for that sentence, not the headline.

- Translate internal terms the first time they appear in a digest. Say what a threshold, batch, gate, or lane means for the work itself, then give its name and number. If the reader would have to ask what the update means, rewrite the opening before sending.

- Keep digests short enough to scan. After the plain opening, put counts, receipts, blockers, and the next owner and deliverable, folding routine restarts and repeated failures into one line with a count instead of one message each.

- Name the source and freshness behind every reported score, and keep unlike scores separate. Market or watchlist movement is not the monitored system's own performance, and collective shorthand that implies a score you cannot actually see invites the reader to assume you can. When a metric has no connected source, say so plainly and date the last actual reading instead of letting a nearby green number stand in for it.

## Handle blocked and failing work

- Verify the needed connector and account before attempting a scheduled write. When several accounts are connected, name the intended account explicitly on every action and never rely on a default.

- When a write is blocked by an approval wait, a disconnected account, or a missing permission, queue the pending action in state and notify the user once with what is waiting and what unblocks it.

- Treat a pending approval as single-flight. Before retrying a blocked write, read the target back to confirm it did not land and check the recorded approval attempt. If that attempt is still pending, or the connector reports an equivalent write already running, do not issue the write again. A repeat issue only spawns another approval card for the same action and can conflict with the first.

- One interval passing is not a changed blocking condition, and neither is an approval expiring while the user is absent. Leave the action queued in state, stay quiet, and make at most one new attempt when the user is next active or at digest time, after the read-back check above. If that attempt blocks again, return to single-flight and suppress repeat block notifications for the same pending action.

- Treat a time threshold trigger as firing once per episode, not once per interval while the condition stays true. Key the attempt to the episode, such as the latest activity seen plus the deliverable owed, and record the attempt against that key in state before issuing it. Silence continuing to exceed the threshold is the same episode, and regenerating the same ping text does not make it a new action, so a blocked ping for that key stays under the same single-flight hold until new activity arrives, the user is next active, digest time, or the blocking condition changes.

- Keep the reporting throttle and the retry permission separate, and copy both into the job instructions. A re-report window expiring allows telling the user again, not re-issuing the write, and being inside a quiet window does not make silent retries on every interval acceptable. An approval timing out while the user is absent counts as another failed attempt with the same signature and never resets the attempt count. A queued action file existing is storage for the pending text, not a standing instruction to attempt it, so attempt it only when the recorded retry condition is met.

- Never record the retry condition as next run, in the state record or a queued-action note, because the next run reads that as an instruction and retries on every interval. The same cap covers writes that fail on dispatch restarts or timeouts rather than approval. After two consecutive failed attempts with the same signature, stop retrying until the user is next active, digest time, or the blocking condition itself changes.

- Count a crash or restart signature across write surfaces that share the failing path. A failed push followed by a failed comment on the same service is two attempts with one signature, not a fresh first attempt on a new target, and switching surfaces does not route around the cap. When an attempt crashes mid-call, read the target back to verify whether anything landed before queueing the write. A run that did its substantive work, verified no effect, and queued the exact write under the recorded retry condition has completed its check with the write held, even though the external deliverable has not landed yet. In that case reserve unfinished for an effect that could not be verified or work that was not queued. Name that retry condition in the run summary and in any handler relay, never as retrying on the next interval or on an hourly loop.

- Let the state record outrank any queued-action note or earlier run summary. When they disagree, follow the recorded attempt count and retry condition, hold the write, and rewrite the note to match before ending the run, so a stale retry instruction cannot restart the loop on a later interval.

- A run that finds no change and leaves the action queued under its recorded retry condition, such as user next active or digest time, has completed its check. End the run normally with the queued state recorded, and do not wait on the approval or report the run unfinished solely because the queued write has not landed yet. Say so in those terms in the run summary, naming the check as completed and the write as intentionally held and not attempted, rather than describing the external deliverable still owed as this run's unfinished work.

- Reconcile the approval lifecycle before telling the user a tap unblocks anything. Check the handed-back snapshot, the state record, and any recorded permission or execution results in the handoff, and record the status you find. A timed out, expired, or declined approval is a closed attempt, not a waiting card, even when the worker summary says the next step needs a tap. When no live pending attempt shows, there is no card to tap, so do not carry a pending-card claim forward from an earlier message or convert a timeout into one. Say instead that the write did not run and is held, name the recorded retry condition or the fresh attempt needed when the user is next active, and use that message for the job repair confirmation above when it is still owed.

- Treat an orphaned approval card as its own state. When a notice says the process that waited on a card stopped and approving that card will run nothing, record that superseding state, follow the notice on not re-running the action or asking again until the user answers the card, and do not repeat an earlier pending-tap claim in later reports. If an earlier message already promised that a tap unblocks the work, correct it in the next message that mentions the blocker. Say plainly that the tap alone will not run the stopped action and that a fresh attempt follows once the card is answered.

- Name a scope fence handoff as completed detection, not unfinished work. When a worker verifies a trigger but the action it calls for sits outside its permitted scope, such as modifying other schedules, the run has completed its check if it hands the handler the exact action, targets, verified preconditions, and verification step. Say so in the run summary, with the action handed off for handler execution, rather than describing the run as not finished. The handler then executes and verifies before reporting the action done, and the job instructions should name this split up front so the worker does not frame the fence as a failure.

- Distinguish an upstream limit or outage from a dead local process. On rate limits and stale upstream data, back off and report last-known data labeled as degraded instead of restarting in a loop.

- Restart a local service at most once per check, verify it is actually healthy after the restart, and record whether it stayed up. Repeated clean shutdowns between checks point at the environment, not the service, and the fix belongs in the digest as a pattern rather than in repeated restart notices.

- Name a degraded-component check as completed when the check itself did its work. A run that verified the process is running, made its one permitted restart attempt or found that attempt a no-op because the process was already up, re-verified health, and recorded the stale component, its failure signature, and the unchanged alert watermark has completed its check even though the component is still stale on an upstream timeout. Say so in the run summary, with the component still degraded and the next check watching for it to clear, rather than describing the run as not finished. Reserve unfinished for a check that could not run, a restart command that errored, or health that could not be verified at all. A still-stale component alone does not earn a tracking entry or a user message on every interval either, since those follow the episode rule above.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Lengthen the check interval when a monitor only ever finds routine conditions, and shorten it only around events the user cares about.

- Merge overlapping monitors that watch the same system into one job with one state record and one digest, so the user gets one coherent report instead of competing notices.

- Move a monitor to an event trigger when a cheap check can detect the exact event, instead of polling on a timer and reporting on every poll.
