# Signal adapter

T-114 complete on `model/meridian/T-114`. Starting branch checkpoint was
`674a74a82bcc53b94413a5cd2370f4e7fa630c61`, carrying latest main and T-113.
The final full-source commit SHA and download checksum are recorded in the
outer handoff. This lane exposes all 40 original Signal Lab tools plus one
distinct analysis-to-static-HTML composition. Existing 207 routes remain.

The complete evidence is in `portable_unified/VERIFICATION.json` and
`portable_unified/HANDOFF-T-114.md`. The full 248-route replay and focused
HTML/table readback passed with synthetic local data, no providers or installs.

Next owner is the repository reviewer for independent merge-base and regression
review. Merge after checking the T-113 PR's ancestry; if it was squash-merged,
reapply only the T-114 files listed in the handoff.
