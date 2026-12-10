# Power BI portfolio – digital health analytics

Three Power BI reports and two paginated reports that I designed and built for a digital health product.
They are published here as Power BI Project (`.pbip`) files, so the model (TMDL), the DAX and the report
layout can be read directly on GitHub.

> **All data in this repository is synthetic.** Every person, company, health centre, lab result,
> identifier and e-mail address is invented by the scripts in [`tools/`](tools). Company and product
> names (Medora, gluGo, MEDISUR, ASEGURA, Cobrex, …) are fictional placeholders. No real patient,
> customer or employee data is included.

## What is inside

| Report | Folder | What it shows |
| --- | --- | --- |
| **Companies Insights** | [`reports/companies-insights`](reports/companies-insights) | Health-programme results for corporate clients: onboarding, app activity, weight, BMI, glucose, HbA1c, blood pressure, habits. 22 pages, bilingual (EN/ES), row-level security. |
| **Screening Statistics** | [`reports/screening-statistics`](reports/screening-statistics) | Funnel of a public diabetes screening programme: registration → lab order → lab test → diagnosis → care programme, with lab-result distributions. |
| **Sprint Statistics** | [`reports/sprint-statistics`](reports/sprint-statistics) | Engineering delivery dashboard: sprint completion, bugs and support tickets, response times. |
| **Client Health Report** (paginated) | [`paginated-reports/ClientHealthReport.rdl`](paginated-reports/ClientHealthReport.rdl) | Print-ready client update built on the Companies Insights model. |
| **Screening Weekly** (paginated) | [`paginated-reports/ScreeningWeekly.rdl`](paginated-reports/ScreeningWeekly.rdl) | Weekly PDF summary built on the Screening Statistics model. |

```
reports/             Power BI projects (.pbip + .Report + .SemanticModel)
paginated-reports/   Power BI Report Builder files (.rdl)
data/                Synthetic CSV files, one folder per semantic model
tools/               Python scripts that generate the data and the placeholder logo
```

## How to open a report

1. Install **Power BI Desktop** (Windows) and clone this repository.
2. Open a `.pbip` file, for example `reports/sprint-statistics/SprintStatistics.pbip`.
3. *Transform data → Edit parameters* and set **DataFolder** to the matching data folder on your machine,
   with a trailing backslash, e.g. `C:\repos\pbi\data\sprint-statistics\`.
4. Click **Refresh**. If Power BI asks about privacy levels, choose *Ignore* or *Organizational*.

| Model | DataFolder should point to |
| --- | --- |
| CompaniesInsights | `…\data\companies-insights\` |
| ScreeningStatistics | `…\data\screening-statistics\` |
| SprintStatistics | `…\data\sprint-statistics\` |

### Paginated reports

Rendered examples (synthetic data): [Screening weekly report](ready/ScreeningWeekly.pdf) ·
[Client health report](ready/ClientHealthReport.pdf).

The `.rdl` files query a published semantic model with DAX. To run them, publish the matching `.pbip`
to a Power BI workspace, open the `.rdl` in **Power BI Report Builder** and re-point its data source to
that published model (the workspace and dataset ids in the files are blanked).

## How the demo data works

- **ScreeningStatistics** and **CompaniesInsights** keep their full Power Query layer. The CSV files are shaped
  like raw source tables (`<Schema>.<Table>.csv`, described in `_schema.csv`). A small function, `fnSqlDatabase`,
  stands in for `Sql.Database` and returns the same navigation table, so every query still does its real
  work: filters, joins, pivots, grouping, hierarchy building, unit conversion, de-duplication.
  Helper queries that only feed other queries sit in the *Staging* group and are not loaded into the model.
  The query logic is a faithful reconstruction of the production queries on a fictional schema, server and
  set of identifiers.
- **SprintStatistics** reads a tracker export: one sheet per extract, one row per status transition.
  `fnTrackerWorkbook` stands in for `Excel.Workbook` on a SharePoint file and returns the raw sheets, so the
  queries still promote headers, rebuild ticket history, map dates to sprints and resolve @mentions.
- Many measures use `TODAY()` ("last 7 days", "active plan today"). To keep them meaningful, the loader
  shifts activity dates forward by the number of days since the data was generated
  (parameter **DataAnchorDate**). The reports therefore always look "live".
- All DAX – measures, calculated columns and calculated tables – is the original report logic.
  Only the data source layer was replaced.

### Regenerating the data

```bash
python tools/generate_data.py
```

The generators use fixed random seeds, so the output is reproducible. If you regenerate on another day,
update `ANCHOR` in `tools/common.py` and the **DataAnchorDate** parameter in each model to that date.
`tools/make_logo.py` redraws the placeholder logo (needs Pillow).

## Notes

- In the original solution the models read from an Azure SQL database and SharePoint. Those queries were
  replaced with the CSV loader; server names, credentials and tenant identifiers are not part of this repo.
- Health data shown in the reports is random and has no clinical meaning.
