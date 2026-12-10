# Power BI portfolio: digital health reporting

Three Power BI reports and two paginated reports I built at Nutrix, a digital health company that runs
diabetes and lifestyle programmes for employers and public health organisations.

Nutrix agreed to let me publish this work on one condition: no real data. Everything here runs on
generated data, and client and product names are made up (Medora, gluGo, MEDISUR, ASEGURA, Cobrex).
The report design, the DAX and the Power Query logic are the real thing.

The reports are Power BI Project files (`.pbip`), so the model, measures and queries can be read on GitHub.

## The reports

### Companies Insights

[`reports/companies-insights`](reports/companies-insights)

Employers pay for a health programme for their staff and want to know if it works. Do people sign up?
Do they keep using the app? Is anyone's weight, glucose or blood pressure actually moving?

- Pages follow the member journey: sign-ups, app usage, activity, weight, glucose, HbA1c, general health.
- Row-level security follows the company tree, so each client sees only their own people.
- Results are aggregated: groups and trends, not one person's data.
- English and Spanish, switched with one slicer. About 180 measures.

### Screening Statistics

[`reports/screening-statistics`](reports/screening-statistics)

A public screening programme for type 2 diabetes: register, lab test, diagnosis, care programme.
The weekly question is where patients drop out.

- A funnel from registration to care programme, measured against the enrolment target.
- Every step split by health network and health centre.
- Distribution of lab results and the share of healthy, at-risk and diabetic patients.

### Sprint Statistics

[`reports/sprint-statistics`](reports/sprint-statistics)

A dashboard for the sprint review of a development team: how much was finished, how much slipped from the
last sprint, and which bug reports wait too long for an answer.

- Tasks per sprint, split into new and carried-over work, per developer and for the team.
- Response and solution times for bugs and support tickets, checked against a limit set by priority.
- Tickets where someone was mentioned in a comment and has not replied.

### Paginated reports

Print-ready versions for people who prefer a PDF to a dashboard.

| Report | Built on | Example |
| --- | --- | --- |
| [`ClientHealthReport.rdl`](paginated-reports/ClientHealthReport.rdl) | Companies Insights | [PDF](ready/ClientHealthReport.pdf) |
| [`ScreeningWeekly.rdl`](paginated-reports/ScreeningWeekly.rdl) | Screening Statistics | [PDF](ready/ScreeningWeekly.pdf) |

## Things worth a look

| What | Where |
| --- | --- |
| Company hierarchy of any depth built in Power Query | `Core Companies` in both health models |
| HbA1c brought to one unit from %, mmol/mol or mean glucose | `Care PatientLabTests`, `Docs LabReportItem` in Companies Insights |
| Key-value lab results pivoted into one row per report | `Docs LabReportValues` → `Docs LabReport` |
| One current plan per member out of a full plan history | `Care PatientPlanTerms` in Companies Insights |
| Ticket history rebuilt from status changes and mapped to sprints | `Tasks`, `BugsSupport` in Sprint Statistics |
| Bilingual labels and row-level security | `Translated Localized Labels`, `definition/roles` in Companies Insights |

Queries are in each model's `definition/tables/*.tmdl` and `definition/expressions.tmdl`.
Measures are in `AllMeasures.tmdl` or `_Measures.tmdl`.

## Running it yourself

You need Power BI Desktop (Windows).

1. Clone the repository and open a `.pbip` file, for example `reports/sprint-statistics/SprintStatistics.pbip`.
2. In *Transform data → Edit parameters*, set **DataFolder** to the matching folder under `data/`,
   with a trailing backslash, for example `C:\repos\pbi\data\sprint-statistics\`.
3. Click **Refresh**. If Power BI asks about privacy levels, pick *Ignore*.

The paginated reports need a published model: publish the matching `.pbip`, open the `.rdl` in Power BI
Report Builder and point its data source at that model.

## How the fake data works

The production models read from an Azure SQL database and from Excel files on SharePoint. I did not want
to lose the Power Query work by loading ready-made tables, so:

- The scripts in [`tools/`](tools) generate CSV files shaped like the raw sources, with the usual mess:
  extra columns, deleted rows, other tenants, mixed units, duplicates.
- `fnSqlDatabase` and `fnTrackerWorkbook` stand in for `Sql.Database` and `Excel.Workbook`. They return the
  same navigation table, so every query step after the first does its real job.
- Table and column names differ from the production database. The query logic follows the original step by
  step but is not a character-for-character copy.
- Activity dates are moved forward on refresh, so measures like "last 7 days" keep working.

Regenerate the data with `python tools/generate_data.py`. Seeds are fixed, so the output is reproducible.

Every person, company, lab result and identifier in this repository is generated and has no clinical
meaning. Any match with a real person or organisation is a coincidence.
