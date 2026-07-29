# Sales ETL — NiFi to PostgreSQL Star Schema

An ETL exercise that turns three flat CSV extracts (clients, products, sales) into a **star schema**
in PostgreSQL, with a set of analytical SQL queries and a Streamlit dashboard on top.

Apache NiFi orchestrates the ingestion in the original design; the Python scripts here implement the
transform and load steps and can be run standalone.

> ⚠️ **This repository is public and contains a hardcoded database password.** See
> [Security](#security) before anything else.

---

## Contents

- [Security](#security)
- [Pipeline](#pipeline)
- [Star schema](#star-schema)
- [Running](#running)
- [Analytical queries](#analytical-queries)
- [Dashboard](#dashboard)
- [Files](#files)

---

## Security

**`load_psycopg2.py` and `dashboard.py` both contain a plaintext PostgreSQL password**, committed to
a public repository:

```python
password="hatim120@"     # dashboard.py line 21, load_psycopg2.py line 10
```

The same password also appears in two other repositories (`HCP-chatBot-/config.py`,
`odoo4/Config/odoo.conf`), so it is reused across projects.

**Rotate it everywhere.** Editing these files is not sufficient — the value remains in git history,
and this repository is publicly readable.

The fix is to read credentials from the environment:

```python
import os

conn = psycopg2.connect(
    dbname   = os.environ.get("DB_NAME", "project1"),
    user     = os.environ.get("DB_USER", "postgres"),
    password = os.environ["DB_PASSWORD"],      # no default - fail loudly
    host     = os.environ.get("DB_HOST", "localhost"),
    port     = os.environ.get("DB_PORT", "5432"),
)
```

Both files connect as the `postgres` superuser, which is also worth changing to a least-privilege
role.

## Pipeline

```mermaid
flowchart LR
    subgraph SRC["Source CSVs"]
        C["clients - clients.csv"]
        P["produits - produits.csv"]
        V["ventes - ventes.csv"]
    end

    T["script1_modified.py<br/>clean, dedupe, build dim_temps"]

    subgraph OUT["Transformed CSVs"]
        DC["dim_client.csv"]
        DP["dim_produit.csv"]
        DT["dim_temps.csv"]
        FV["faits_ventes.csv"]
    end

    L["load_psycopg2.py<br/>bulk insert"]
    DB[("PostgreSQL<br/>project1")]
    SQL["analyse_ventes.sql<br/>6 queries"]
    DASH["dashboard.py<br/>Streamlit + Plotly"]

    C --> T
    P --> T
    V --> T
    T --> DC
    T --> DP
    T --> DT
    T --> FV
    DC --> L
    DP --> L
    DT --> L
    FV --> L
    L --> DB
    DB --> SQL
    DB --> DASH
```

### Transform — `script1_modified.py`

1. Reads the three source CSVs with `encoding='latin1'` (the source files are not UTF-8)
2. `drop_duplicates()` and `dropna()` on each
3. **Builds the time dimension** — extracts distinct dates from sales, decomposes into
   `jour` / `mois` / `annee`, and assigns a surrogate `id_temps` from the row index
4. Merges `id_temps` back onto sales to form the fact table
5. Normalises column names
6. Writes four UTF-8 CSVs

The date decomposition is the only real transformation: a conformed time dimension is what makes
"sales by month" and "sales by weekday" answerable without parsing dates at query time.

> The filename and its closing message (*"La connexion PostgreSQL a été désactivée dans cette
> version modifiée"*) indicate this is a modified variant that writes CSVs instead of loading
> directly. `load_psycopg2.py` performs the load as a separate step.

### Load — `load_psycopg2.py`

Reads the four generated CSVs and bulk-inserts each with `cursor.executemany()`, building the
`INSERT` statement from the DataFrame's columns. Loads in dependency order — dimensions first, then
the fact table — so foreign keys resolve.

Wrapped in try/except/finally with a printed checklist on failure (server running, database exists,
user has rights, password correct, tables created).

> **The script assumes the tables already exist** — run `data creation.sql` first. It also does not
> truncate, so running it twice duplicates every row.

## Star schema

Defined in [`data creation.sql`](data%20creation.sql).

```mermaid
erDiagram
    faits_ventes }o--|| dim_temps : id_temps
    faits_ventes }o--|| dim_produit : id_produit
    faits_ventes }o--|| dim_client : id_client

    dim_produit {
        bigint id_produit PK
        text nom
        text categorie
        numeric prix
    }
    dim_client {
        bigint id_client PK
        text nom
        text ville
        text segment
    }
    dim_temps {
        bigint id_temps PK
        int jour
        int mois
        int annee
    }
    faits_ventes {
        bigint id_vente PK
        bigint id_temps FK
        bigint id_produit FK
        bigint id_client FK
        int quantite
    }
```

A textbook star: one central fact table, three conformed dimensions, all keys
`generated always as identity`. `dim_temps` carries a `unique (jour, mois, annee)` constraint so the
same calendar day cannot be inserted twice.

One modelling note: **price lives on `dim_produit`, not on the fact table.** Revenue is therefore
computed as `quantite * p.prix` at query time, which means historical sales are always valued at the
*current* price. A price change silently rewrites history. Storing the transaction price on
`faits_ventes` would be the standard fix.

### Source columns

| File | Columns |
|---|---|
| `clients - clients.csv` | `id_client, nom, ville, segment` |
| `produits - produits.csv` | `id_produit, nom, categorie, prix` |
| `ventes - ventes.csv` | `id_vente, date, id_produit, id_client, quantite` |

## Running

```bash
pip install -r req.txt          # pandas, sqlalchemy, psycopg2-binary
pip install streamlit plotly    # for the dashboard - not in req.txt
```

```bash
# 1. Create the schema
psql -U postgres -d project1 -f "data creation.sql"

# 2. Transform
python script1_modified.py

# 3. Load
python load_psycopg2.py

# 4. Analyse
psql -U postgres -d project1 -f analyse_ventes.sql

# 5. Dashboard
streamlit run dashboard.py
```

Create the database first: `createdb project1`.

> `req.txt` (note: not `requirements.txt`) lists only pandas, sqlalchemy and psycopg2-binary.
> `dashboard.py` additionally needs **streamlit** and **plotly**, neither of which is listed.

## Analytical queries

Six queries in [`analyse_ventes.sql`](analyse_ventes.sql):

| # | Question |
|---|---|
| 1 | Best-selling products by total quantity |
| 2 | Most profitable products (quantity × unit price) |
| 3 | Sales distribution by product category, with percentage share |
| 4 | Sales over time, by month |
| 5 | Top customers by purchase volume |
| 6 | Sales distribution by day of week |

Queries 4 and 6 are what justify the time dimension — both are simple `GROUP BY` on `dim_temps`
columns rather than date arithmetic on every row.

## Dashboard

`dashboard.py` — Streamlit with Plotly:

- Four headline statistic tiles
- Monthly sales evolution, split into **Montant** (revenue) and **Quantité** tabs
- Category breakdown — pie chart and bar chart side by side
- Top 10 customers as a table
- Top 5 products as a chart

Uses `@st.cache_resource` for the connection and `@st.cache_data` for query results, so re-renders
do not re-query. Errors surface as a Streamlit message listing the required tables rather than a
stack trace.

The UI is in French.

## Files

```
data creation.sql        Star schema DDL
script1_modified.py      Transform - CSV to dimensional CSVs
load_psycopg2.py         Load - CSVs to PostgreSQL
analyse_ventes.sql       6 analytical queries
dashboard.py             Streamlit + Plotly dashboard
req.txt                  Dependencies (incomplete - see Running)

clients - clients.csv    Source extract
produits - produits.csv  Source extract
ventes - ventes.csv      Source extract

dim_client.csv           Generated by script1_modified.py
dim_produit.csv          Generated
dim_temps.csv            Generated
faits_ventes.csv         Generated
```

Source filenames contain spaces (` - `), a Google Sheets export artefact. Quote them in shell
commands.

## Known limitations

- **Credentials hardcoded in two files** in a public repository — see [Security](#security)
- `load_psycopg2.py` has no truncate or upsert; re-running duplicates all rows
- `req.txt` omits `streamlit` and `plotly`
- Source CSVs are `latin1`; outputs are UTF-8 — mixing them will produce mojibake
- `dropna()` drops any row with a missing value in any column, with no reporting of how many
- Revenue is computed from the current product price, so price changes retroactively alter
  historical figures
- No NiFi flow definition (`.xml` / `.json` template) is committed, despite the project name — only
  the Python implementation of the transform and load is present
