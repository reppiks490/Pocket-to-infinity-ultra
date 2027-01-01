# Cross Workspace Handoff

## Prove the destination before building the payload

- Inventory the entirety before promising access. List each category with its size and where it lives now, and separate what the recipient needs first to understand the work from the bulk bytes needed to run it.

- Probe the destination in the order the recipient will use it. Confirm the destination exists, its visibility is the intended one, the right account can write there, and each planned operation is actually supported, including creating a repository or folder and uploading release assets or large files when those are part of the plan.

- Read the destination connector doc with `muse.connector_search` before relying on a remembered capability or size limit. Run a harmless canary at the intended part size, or upload one real part first and read it back, before splitting or archiving the whole payload.

- Treat conflicting limit claims as unverified until the canary settles them. Check per-file limits, total volume, link expiry, and how many files one approval covers, because each one can force a different part size or route.

- Land the recipient-visible minimum first. Create or confirm the destination, publish the handoff or index and the task board, and verify them by reading them back before starting bulk packaging or transfer.

- Never tell the user to point other people or models at the destination until that read back succeeds. Staged files, a running upload, and a planned repository are not access, and saying otherwise sends recipients to an empty door.

- Name every user-only step as soon as the probe finds it, before bulk work begins. Say exactly what the user must do, such as creating the repository, changing its visibility, or connecting an account in another workspace, and what that step unlocks.

## Package for the verified route

- Split the payload to the verified limit with headroom, and write checksums plus a manifest that maps every category in the inventory to its destination location. Keep the counts separate for what is in the destination, what is in transfer parts, what is still only on this machine, and what was excluded.

- Post download links incrementally as each part lands, with the expiry time beside them, instead of waiting for the full set. Label a temporary link bridge as a bridge and name the permanent home and the claimed task that moves the parts there before the links expire.

- Batch approvals before starting. Group writes and use a multi-file upload where the route offers one, and verify a waiting command is still alive before telling the user a tap will unblock it.

- Verify the approval batch limits themselves before promising fewer taps. Read the shipped `file_hosting` skill for built-in storage and check both the files per approval and the bytes per approval, then compute the inherent batch count from whichever limit binds first and state that count up front. A dry-run verified script proves the script runs, not that the upload tool will accept the batch, so never promise one approval for a whole archive until a real batch at that size has been accepted.

- Serialize approval-gated lanes so only one approval card is pending at a time. Parallel lanes that each fire cards flood the chat even when each lane batches correctly, and the user then has to delete cards just to keep talking. When the user says cards are flooding, stop firing card-generating work that turn, keep only work that needs no card, and resume gated batches one at a time only on their explicit go-ahead.

- Say where each tap lands before asking for it. Name the recipient-visible file, issue, or index that changes, and name any final home that stays empty until a recipient or the user completes a later step, so a tap never looks wasted because someone checked the final home first.

- Do not leave approval-gated bulk work as the overnight plan when the user is away. Finish the work that needs no tap, record the exact resume point and remaining part count, and resume the gated step first when the user is next active instead of letting an expired card stall the whole handoff silently. Repeat this after every expiry, because a second overnight expiry is a planning failure, not bad luck.

- Re-run the entirety inventory at closeout, not only at the start. Include work created while the export ran and every byte added since the last snapshot, then build a delta archive for that growth. An accounted local-only remainder is not a complete export when the user asked for everything, so keep exporting until the remainder is zero apart from rebuildable environments or exclusions the user accepted.

- Reconcile the part inventory against the upload log at build time, after every batch, and before any deletion. Every part is in exactly one state, present locally, linked with its link and expiry recorded in a durable log, or missing, and a missing part with no log entry means the archive cannot reassemble as built. Surface that gap the moment the count disagrees and rebuild the affected segment from retained source, instead of discovering it when the user asks about an expiring archive.

- Never delete a part or segment chunk without a durable upload-log entry for it, and give each segment one writer at a time. A lane that deletes chunks it did not upload, with no links recorded anywhere, turns a finished segment into a rebuild. Delete chunks only after their links are logged, and record whether the source bytes are retained locally so the segment can be rebuilt if the links expire unused.

- Size segments to the workspace quota, not to free disk. A build can hit the workspace quota while the filesystem still shows tens of gigabytes free, so check the quota headroom before building, and upload and delete one segment before building the next when quota is the binding limit. Keep resume scripts and upload state in the persistent workspace, never only in a temporary directory that a restart wipes.

- Report the expiry clock before the first link expires, not after the user asks. For each archive state when its links start expiring, whether the source bytes are still verified present locally, whether the local chunks were deleted, and whether a recipient has confirmed restore. Link expiry with source retained costs recipients download access, not the data, and saying which risk is real keeps an access problem from reading as data loss.

- Clean extra duplicate copies proactively once a hash-checked copy is recipient-visible, keeping one local original until a recipient confirms restore. Report the disk freed and what was kept, and never delete a sole copy or an unverified original to make room.

- Keep credentials out of the handoff itself. Record only the name of each credential, the service it belongs to, and where the recipient reconnects it, never the value, even when the user asks for values to be stored in the shared place.

- Put a claim protocol in the destination when several recipients may pick up the work. Give each task an identifier, let the first visible claim win with an expiry, and relay a claim on behalf of a recipient whose write access is rejected so nobody duplicates claimed work.

## Keep authorized lanes moving

- Launch the next authorized wave in the same turn a wave lands when a queue remains. Commit or export each lane at its end, then start the next lane before reporting, so the report describes running work rather than an idle gap.

- End a status report with running lanes, a named blocker, or a decision only the user can make. Do not end with no lanes running and an invitation to say keep working when standing authorization already covers the queue.

- Park only the lane that hit a blocker, such as an approval wait or an execution-risk stop, and keep independent lanes moving. Name the exact question that unblocks the parked lane and what continues meanwhile.

## Verify from the recipient side

- Verify as the recipient, not as the owner. List or clone the destination, open the handoff, download at least the first part, check its hash, and run the restore or entrypoint smoke test in a clean folder when that is feasible.

- Report recipient visibility from evidence only. A claim, registration, commit, or download receipt proves a recipient saw the work, and the absence of read receipts means unseen stays unknown rather than assumed.

- Lead the report with one plain sentence on what recipients can actually do now. Then give the entirety accounting, the expiry on any temporary links, what remains only on this machine, and the single next step with its owner.

- Correct an earlier access claim in the next message when the probe or a recipient shows it was wrong. Say what is verified true, what is blocked, and what happens next, without arguing or repeating the original promise.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Ask one recipient to restore from the first posted parts while the rest upload, so a broken manifest or entrypoint surfaces before the full transfer finishes.

- State exactly which snapshot or delta each recipient restored, so later growth never leaves two recipients building on different bases without knowing it.
