"""
Orchestrator.
Runs Extract -> Transform -> Load -> Data Quality in sequence, logging the
start/end of each stage with row counts. In a production setting this
function is what an Airflow DAG or a CI/CD job would call as a single unit.
"""
import logging
import sys
import time

from pipeline import extract, transform, load, data_quality

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout), logging.FileHandler("output/pipeline_run.log", mode="w")],
)
logger = logging.getLogger("pipeline.run")


def run():
    t0 = time.time()
    logger.info("=== PIPELINE RUN START ===")

    logger.info("--- Stage 1: EXTRACT ---")
    raw_customers = extract.extract_customers()
    raw_products = extract.extract_products()
    raw_orders = extract.extract_orders()

    logger.info("--- Stage 2: TRANSFORM ---")
    customers = transform.transform_customers(raw_customers)
    products = transform.transform_products(raw_products)
    valid_customer_ids = set(customers["customer_id"])
    valid_product_ids = set(products["product_id"])
    orders, orphans = transform.transform_orders(raw_orders, valid_customer_ids, valid_product_ids)

    logger.info("--- Stage 3: LOAD ---")
    load.load_all(customers, products, orders, orphans)

    logger.info("--- Stage 4: DATA QUALITY ---")
    results = data_quality.run_checks()
    report_path = data_quality.write_report(results)
    failed = [r for r in results if not r["passed"]]

    elapsed = time.time() - t0
    logger.info(f"=== PIPELINE RUN COMPLETE in {elapsed:.2f}s | "
                f"{len(results) - len(failed)}/{len(results)} DQ checks passed | report: {report_path} ===")

    if failed:
        logger.error(f"PIPELINE FAILED DATA QUALITY: {[f['check'] for f in failed]}")
        sys.exit(1)


if __name__ == "__main__":
    run()
