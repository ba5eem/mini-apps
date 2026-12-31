# Roadmap: the Bitzy redesign

| # | Milestone | Status |
|---|---|---|
| 1 | Audit and research | Done. See `docs/research-and-positioning.md` and, for the iPhone app, `docs/ios-app-audit-and-plan.md`. |
| 2 | Design agreement | Approved on the third proposal, "every square is a whole app". See `docs/design-direction.md`. |
| 3 | Website | Built and deployed, with every nano app in the catalog (the count is on the site; it changes too often to keep here). Checked at phone and desktop widths. |
| 4 | iPhone app | Plan approved and written (`docs/ios-app-audit-and-plan.md`). Not yet built: it needs a Mac with Xcode. Checklist in `reader/TESTING.md`. |
| 5 | Polish and validation | Not started. |

## Beside the redesign: a file with no radio

An experiment, written on 22 December 2026, paused on 31 December, and not yet tried on a phone. Pick it up from `docs/moving-code-pick-up.md`. It is a file of up to 5 MB sent from a computer's screen to the iPhone by moving code, with no Wi-Fi, Bluetooth or signal. The design is `docs/moving-code-megabytes-design.md`.

| Step | Status |
|---|---|
| Packets and sums for a file | Done, with checks (`node tools/send-test.js`). |
| The sending page, `/send/` | Done, with checks in a test browser. Linked from `/color/` only. |
| The reader | Written. Not built on the Mac, not tried on a phone. Rows S1 to S17 of `reader/TESTING.md`. |
| The usual setting, the real speeds, and what to say in public | Waits for the phone. |

## Before launch, outside the redesign

- Read Apple's guideline 4.7 on mini apps in full and check Bitzy against it.
- Trademark and App Store name search for "Bitzy" (note the toy called Bitzee).
- Set `readerLink` in `package.json` once the app has an App Store address.
