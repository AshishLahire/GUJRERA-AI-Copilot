# What to type in each tab

Every input below was run on 27 November 2026 on fresh copies; the result column is what the app gave.
Figures that grow daily (interest) are marked "about". Password for every login on the local copy: `gujrera-demo`.

The app is http://localhost:5192 (16,257 real projects from the public portal). There is no demo data.

## Citizen, not logged in

| Tab | Type or click | Result |
|---|---|---|
| Overview | Switch language ગુ → हि → EN; click a suggested question | 16,257 projects; charts by district |
| Ask Saathi | `Approved projects in Gandhinagar` | 1,685 registered projects |
| | `ગાંધીનગરમાં કેટલા પ્રોજેક્ટ છે?` | Same answer, in Gujarati |
| | `શિલ્પ રેવન્તા નું પઝેશન ક્યારે મળશે?` | Completion date 31 December 2024, now passed |
| | `बिल्डर ने तय तारीख पर फ्लैट नहीं दिया, मैं क्या कर सकता हूँ?` | RERA Act Section 18, cited |
| | `Is Qwzx Plaza registered?` | "Could not find" (never guesses) |
| | `Is PR/GJ/SURAT/OLPAD/SUDA/RAA99999/010122 registered?` | Not in the registry |
| | `How many projects are delayed?` | 9,433 of 16,257 past their completion date, table by district |
| | `Projects in Bopal`, then `which of these were registered after 2020?` | List, then the list narrowed |
| | `How do I file a QPR?` | RERA Act Section 11 (the promoter's quarterly update) |
| | `What is RERA?` | Short explanation |
| | `Which projects are under scrutiny?` | "Available to GUJRERA officers" (internal data protected) |
| | `how do i cook dal` | Politely out of scope |
| Ask Saathi: file a complaint | `I want to file a complaint` → `Shilp Revanta` → `The builder has not given possession on the promised date` → `Refund with interest` → `Test Buyer` → `9999999999` → `skip` → `skip` → `yes` (agree) → **Submit** | Reference number (MOCK-CMP-2026-…) and a 6-digit tracking code: **write both down** |
| My complaint | The reference and the tracking code → **Add documents** → any PDF (e.g. `docs/samples/circulars/sample_circular_qpr_en.pdf`) | Complaint status; the document listed |
| Check an ad | Sample **"a registration number that is not in the registry"** → **Check** | Red: not found; "do not pay" |
| | The Gujarati sample (ad with no RERA number) → **Check** | No RERA number |
| | Paste `SHILP REVANTA, Sanand. GujRERA Reg. No: PR/GJ/AHMEDABAD/SANAND/AUDA/MAA07874/050121. Possession Dec 2024.` → **Check** | Number found; possession date compared with the registry |
| | **Report this ad to GUJRERA** on the red result | Sent to the officers' Ad enforcement list |
| Before-you-buy report | Type `Shilp Revanta`, pick it → **Save as PDF / Print** | One-page report |
| Interest calculator | From the report: **Interest the builder owes me** → Amount `5000000` → **Calculate** | About ₹10,44,000 for 696 days at 10.95% (SBI MCLR + 2%) |
| | Choose **withdraw**; payments `1000000` on 10 Jan 2022 and `2000000` on 1 Mar 2023 → **Calculate** | Refund of ₹30,00,000 plus interest |
| Agreement checker | **Load the one-sided sample** → **Check** | Clauses that break the model agreement, with the rule |
| Watched projects | Log in `citizen_01`; open the Shilp Revanta report → **Watch this project** | Listed under Watched projects |

## Officer `officer_surat`

| Tab | Type or click | Result |
|---|---|---|
| My work queue | (opens on login) | Surat only: registrations ending, projects past their date |
| For officers | `What percentage of projects are delayed?` | Statement, table, chart, SQL shown |
| | `Show district-wise project registration trends`, then `last 3 years` | Trend; then narrowed |
| | `સુરતમાં કેટલા પ્રોજેક્ટ નોંધાયા?` | Same kind of report, in Gujarati |
| | `कितने प्रोजेक्ट की समापन तिथि बीत चुकी है?` | In Hindi |
| | **Export to Excel**; **Save** | .xlsx file; saved report |
| | `Projects registered in Ahmedabad` | Refused: "Your access covers Surat district only"; logged |
| | `delete all projects` | Refused: read-only |
| Ad enforcement | (after reporting the fake-number ad above) | The reported ad, grouped by project |

## Officer `officer_state` (statewide, admin)

| Tab | Type or click | Result |
|---|---|---|
| Complaint desk | Open the complaint filed above → **Hearing scheduled**, date, place `GujRERA office, Gandhinagar, Court 2` → **Update** | Then in **My complaint** (buyer): next hearing, in N days, at that place |
| For officers | `How many complaints were received this quarter?` | Includes the complaint just filed |
| Data onboarding | Upload `docs/samples/department_project_details_sample.csv` → check → **Load** | 8 changed, 2 rejected (download the rejected rows) |
| Ask Saathi | `RERA approved projects in Bopal` (after loading) | Now matched by address |
| Circulars | Upload the 3 PDFs in `docs/samples/circulars/` → **Publish** | Scanned Gujarati circular read by OCR |
| Ask Saathi | `QPR ભરવા અંગે પરિપત્ર શું કહે છે?` | Answer citing the sample circular and page |
| Accuracy | **Run the test set**; manual report time `45` | POC measures with figures (about 1 to 3 minutes) |
| Users and roles | Add `officer_rajkot_demo`, role officer, district Rajkot → **Reset password** → **Disable** | New temporary password; account disabled |
| Audit log | Open | Every question, report, export and load above |

## After the department's export is loaded

| Tab | Login | Type or click | Result |
|---|---|---|---|
| Data onboarding | `officer_state` | Upload the department's files: complaints, orders, notices, scrutiny, defaults | Each recognised and checked; rejected rows listed with reasons |
| For officers | `officer_state` | `Projects under scrutiny in Ahmedabad` | The projects under scrutiny, with the SQL shown |
| | | `Developers issued notices in the last six months` | Developers and notices |
| | | `Defaulting developers in Ahmedabad in the last six months` | Developers, with "default" defined |
| | | `Penalty orders with amounts` | Orders and amounts |
| Ask Saathi | not logged in | `Are there complaints against <a builder in the export>?` | Complaint count, open ones, orders |
| For promoters | a promoter account | Open; ask `Have I received any notices?` | Its own dues, notices, applications, quarterly reports |

## Do not use in the demo

- The **microphone** for Gujarati or Hindi: it gets 2 and 3 of 10 test questions right until IndicConformer is installed. Type instead (English voice works).
- Builder names, complaints, scrutiny, notices, defaults, penalties and promoter dues: the public data has none. They appear after the department's export is loaded (Data onboarding).
