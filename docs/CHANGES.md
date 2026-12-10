# Agentic LOS: changes since the original build

**Where each change stands**
- **Live:** merged into `main` (PR #2) and running on the hosted app.
- **This PR:** finished and tested, in the pull request into `main`. Not deployed yet.

Full test suite with all changes: **517 passed, 0 failed** (8 skipped). End-to-end runs through the web API, from Prospect Origination to Disbursement, pass for an existing borrower (Infosys) and a new-to-bank prospect (Dixon, documents uploaded by hand).

---

## 1. Look and navigation (Live)
- **Left menu**
  - When a proposal is open, the left menu shows **This proposal**, with two collapsible groups:
    - **Sections:** these replace the old tabs. A yellow badge shows how many sections need you.
    - **Reports & Governance:** the items that were in the old ⋯ menu.
  - Below 860 px wide, the menu becomes a bottom bar.
- **Labels and colours**
  - Labels are in sentence case.
  - Reference cards are flat. Cards that need you are lifted and have an orange edge.
  - Colours have one meaning each:
    - orange: your action;
    - green: done;
    - red: a real problem;
    - gold: the brand only.
  - Keyboard focus is outlined, and animations are reduced for users who ask for that.
- **Header**
  - Desktop no longer has the "Current stage" tile.
  - Ratings read "After CAM" or "Unrated".
- **Confirmations:** every action shows a short confirmation message.

## 2. Credit Copilot (Live)
- **Opening and closing**
  - The panel is closed by default. It opens itself only when Copilot has a question for you.
  - The gold **Copilot** button at the top right opens it from any page.
  - **Clear chat** hides messages from view only; the audit trail keeps everything.
- **Help guide**
  - Copilot answers how-to questions about every screen and stage, with or without AI.
  - "What does … mean?" is answered from the user guide's glossary.
- **What is still missing?** lists open items from the proposal's current state, before and after the CAM.
- **Ask Copilot** sits on every blocker. The answer covers what the blocker means, why it applies and how to clear it, with buttons that take you to the right place.
- **AI errors** go to the server log, not the chat. Without AI, answers drawn from the proposal's record read as sentences.
- **Tour:** a one-minute tour is offered once to each officer. Type "tour" in Copilot to run it again.

## 3. Workflow and screens (Live)
- **Get started:** a strip for the RM at Prospect Origination that ticks itself off as steps are done.
- **Bottom bar:** each blocker links to where it is fixed and has its own **Ask Copilot**. Long lists are shortened.
- **Work queue**
  - A "What's next" column, with the most urgent proposals first.
  - Filters and the last section opened are remembered.
  - A **Next in my queue** button.
  - A bell for updates: proposals returned to you and clarifications answered or asked.
- **Data Sources**
  - Drag and drop many PDFs at once; each is sorted to its source automatically. On 269 test documents none was sorted to the wrong source.
  - The card shows only the sources that need you, with "Show all" for the rest.

## 4. Credit checks and document reading (Live)
- **Bank statements and GST**
  - Real bank statements are read (any bank's transaction list), as are GSTR-3B returns downloaded from the GST portal.
  - Several files are combined. AI is used only for layouts the code cannot read, and any file that could not be read is named.
- **Debt and EBITDA checks**
  - Debt is compared with the bureau report in the right direction.
  - An EBITDA override is no longer flagged as bad data.
  - The CMR rank is used as the bureau score.
- **Recommend** is blocked until every HIGH or CRITICAL challenge has been answered.
- **CARO rules** (auditor report) quote the text around the match, so there are no false default or wilful-defaulter flags.
- **Regulatory lists:** new-to-bank prospects can now upload the regulatory-list search report. Before this, they could never be submitted.
- **AI outages** fail fast, and scanned documents get a warning.

## 5. Uploads and settings (This PR)
- **Any file format:** Word, Excel, images and similar files are turned into PDF before they are read (`src/flow/to_pdf.py`). The hosted app takes PDF only.
- **Demo shortcuts are hidden from officers.** Both have a switch in `config/data_sources.yaml`; set them to true only on a UAT or demo server:
  - **Load test pack:** `test_packs.enabled`
  - **Add demo executed / signed documents:** `demo_shortcuts.enabled`

## 6. Fixes from UAT round 1 (This PR, December 2026)
Found by manual testing of Titan, KPI Green and H.G. Infra on the hosted app.

| # | Issue found | Fix |
|---|---|---|
| 1 | CAD had to upload executed documents one at a time | Conditions Precedent has a **drop box for all executed documents**. Each is filed against its own condition by title, wording and file name; one it cannot place is listed for a row upload |
| 2 | Copilot's **Upload here** filed a board resolution under Insurance | Files each document by what it is. Only a document it cannot identify goes to the condition Copilot asked for. Several files at once are allowed |
| 3 | The "Copilot needs" box kept an old count ("1 of 7 met") | The count updates without posting a new message |
| 4 | A new prospect's upload box was hidden until **Generate IP CAM** | Data Sources and its drop box show from the start. The first drop runs every data agent, the online services included |
| 5 | Executed loan documents dropped on Data Sources were filed as KYC | They are refused with "upload at Post-sanction". Board resolutions are still accepted under KYC. Tested with no false refusals on 364 source documents |
| 6 | A wrongly filed document could not be removed | Each document has an **×**. The file is moved aside (not deleted) and the agent reads what is left |
| 7 | The news check (adverse media) showed "API · live" and "API unavailable" together | A failed service shows **"API · not responding"** |
| 8 | Technical error text ("api.gdeltproject.org is paused…") | *"The online service is not responding right now. Try Re-run agents in about 15 minutes. This does not block the CAM."* |
| 9 | The GST vs revenue blocker did not say how to clear it | *"Data check failed: … — explain the difference to clear it"*, with an **Explain** link to the explanation box |
| 10 | Demo buttons were visible to officers | Hidden behind `demo_shortcuts.enabled` (see section 5) |

**Still open**
- Titan's Copilot count went *down* (6 → 2 → 1). That points to conditions being re-opened or rebuilt; check **Activity** on LOS-261206-F6A7.
- `docs/USER_GUIDE.md` does not yet describe the drop boxes or the × button.

## 7. UAT test material (This PR)
- **Executed documents** (7 per company) for Infosys, Titan, TCI, KPI Green and H.G. Infra, and **regulatory-list reports** for TCI, KPI Green and H.G. Infra, all labelled DEMO:
  - executed documents: `test-documents/<company>/make_executed_documents.py`
  - regulatory-list reports: `scripts/make_registry_search_report.py`

## 8. Names of stages, roles and buttons (This PR, December 2026)
- **Stages** (sign-in cards and stage names; the tracker's short name in brackets where it differs):

  | Was | Now |
  |---|---|
  | Origination | Prospect Origination |
  | Credit Underwriting | Detailed Processing (tracker: Underwriting & Risk Analysis) |
  | Sanctioning Authority (DoFP) | Sanction Approvals |
  | Credit Administration (CAD) | Post Sanction Processing |
  | Disbursement Operations | unchanged (tracker: Disbursement) |

- **Role:** Credit Underwriter → **Credit Officer**. Overrides it makes are **Credit Officer Overrides**.
- **Buttons:** Submit for Underwriting → **Submit for Detailed Processing**; Recommend for Sanction → **Recommend for Sanction Approval**; Return to Underwriting → **Return to Detailed Processing**; Return to CAD → **Return to Post Sanction Processing**.
- **CAM → IP CAM:** **Generate IP CAM** and **Ingest Bank IP CAM**.
- **Sign-in page:** the unit line on each card is replaced by an italic *"Also accessible to: …"* (Analyst; Risk Officer; Individual/Committee Approvers; Relationship Manager/Analyst; Disbursement Manager). The first assurance reads "Maker-checker and approval authority matrix aligned policy approvals", and the introduction names the new stages.
- **Messages, Copilot help, reports and docs** use the new names. The "Provided by" tiles and a figure's source tag take the tracker names from `config/flow.yaml`.

## Next steps
1. Review and merge this pull request.
2. Redeploy to Cloud Run. Decide first whether the UAT server keeps the demo shortcuts (`demo_shortcuts.enabled`) and Load test pack (`test_packs.enabled`, off in this PR).
3. Optional: install LibreOffice in the image so old binary .doc / .xls / .ppt uploads are converted too.
