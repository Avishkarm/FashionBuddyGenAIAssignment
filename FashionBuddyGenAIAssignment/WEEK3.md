# Week 3: Orchestration for fashion product catalogs

## Run it (in the Ubuntu terminal)

```bash
cd /mnt/c/Users/shriy/Desktop/FashionBuddyGenAIAssignment/FashionBuddyGenAIAssignment
bash week3.sh setup                    # once: installs Python 3.12, Airflow and the libraries

bash week3.sh run data_quality         # Task 3
bash week3.sh run catalog_ingestion    # Task 1
bash week3.sh run embedding_refresh    # Task 2
bash week3.sh search                   # Task 6: search and give feedback
bash week3.sh report                   # Task 6: SQL reports on the log
```

To run all three DAGs in Airflow and see the results together, use `bash week3.sh demo`.

For only the Airflow web UI, run `bash week3.sh start`, open http://localhost:8080 and
log in with the user and password from `bash week3.sh password` (in a second terminal).

## What each task does

| Task | Files | Workflow |
| --- | --- | --- |
| 1. Catalog ingestion | `dags/catalog_ingestion_dag.py` | Read Catalog → Validate Data → Generate Embeddings → Load Astra DB |
| 2. Embedding refresh | `dags/embedding_refresh_dag.py` | Detect Changes → Regenerate Embeddings → Update Astra DB |
| 3. Data quality | `dags/data_quality_dag.py`, `pipelines/quality.py` | Catalog Validation → Rule Validation → Report Generation |
| 6. Search logging | `scripts/search_products.py`, `pipelines/search_log.py`, `SQL/search_log_*.sql` | Captures query, timestamp, products returned, user feedback |

The DAG files define the workflow. The logic they share is in `pipelines/`.

## Design choices to explain in the demo

- **Invalid products do not stop the load.** They go to `Reports/rejected_products.csv`
  with the reason. If more than 10% of the catalog is invalid, the load stops.
- **Retries are safe.** Products are replaced by `_id`, so running a DAG twice never
  creates duplicates.
- **Changes are found with SHA-256 hashes.** One hash covers the text that is embedded,
  another covers price and URLs. A new price updates Astra without a new embedding.
- **Tasks pass file paths, not data.** Airflow's XCom is meant for small values, so rows
  and vectors go through `data/staging/`.
- **Quality checks have two levels.** Errors fail the DAG after the report is written.
  Warnings are only reported.
- **Products missing from the CSV are counted, not deleted** from Astra DB.

## Demo: show the refresh detecting a change

1. Run `embedding_refresh`. It should report every product as unchanged.
2. In `data/product_catalog.csv`, change one price and one description, then save.
3. Run it again. It reports 1 changed and 1 metadata, and regenerates 1 embedding.
