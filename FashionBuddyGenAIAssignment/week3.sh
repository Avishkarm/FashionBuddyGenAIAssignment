#!/usr/bin/env bash
# Week 3 helper for Ubuntu (WSL). Usage:
#   bash week3.sh setup              install everything (once)
#   bash week3.sh run <dag_id>       run one DAG now and print its logs
#   bash week3.sh demo               start Airflow, run all DAGs, show the results
#   bash week3.sh start              start the Airflow web UI on localhost:8080
#   bash week3.sh password           show the Airflow login
#   bash week3.sh search ["query"]   search the catalog and log it
#   bash week3.sh report             print the search log reports
set -euo pipefail

PROJECT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
AIRFLOW_VERSION=3.4.1
PYTHON_VERSION=3.12
VENV="$HOME/fashionbuddy-venv"

# Airflow's own files stay on the Linux disk, which is much faster than /mnt/c.
export AIRFLOW_HOME="$HOME/fashionbuddy-airflow"
export AIRFLOW__CORE__DAGS_FOLDER="$PROJECT/dags"
export AIRFLOW__CORE__LOAD_EXAMPLES=False
export PATH="$VENV/bin:$HOME/.local/bin:$PATH"
export PYTHONDONTWRITEBYTECODE=1

setup() {
    if ! command -v uv >/dev/null; then
        echo ">> Installing uv (Python installer)"
        if ! command -v curl >/dev/null; then
            sudo apt-get update && sudo apt-get install -y curl
        fi
        curl -LsSf https://astral.sh/uv/install.sh | sh
    fi

    echo ">> Creating Python $PYTHON_VERSION environment in $VENV"
    uv venv --allow-existing --python "$PYTHON_VERSION" "$VENV"
    export VIRTUAL_ENV="$VENV" UV_HTTP_TIMEOUT=300

    local constraints="https://raw.githubusercontent.com/apache/airflow/constraints-$AIRFLOW_VERSION/constraints-$PYTHON_VERSION.txt"
    echo ">> Installing Airflow $AIRFLOW_VERSION"
    uv pip install "apache-airflow==$AIRFLOW_VERSION" -c "$constraints"
    echo ">> Installing PyTorch (CPU build, avoids several GB of GPU files)"
    uv pip install torch --index-url https://download.pytorch.org/whl/cpu
    echo ">> Installing the Astra DB and embedding libraries"
    uv pip install -r "$PROJECT/requirements-week3.txt" -c "$constraints"

    echo ">> Creating the Airflow database"
    airflow db migrate
    airflow dags reserialize
    airflow dags list
    echo
    echo "Setup finished. Next: bash week3.sh run data_quality"
}

# Print "<state> <run_id>" for the latest manual run of a DAG.
latest_run() {
    airflow dags list-runs "$1" -o json 2>/dev/null | python -c '
import json, sys
text = sys.stdin.read()
runs = json.loads(text[text.index("["):])
runs = [r for r in runs if r["run_id"].startswith("manual")]
last = max(runs, key=lambda r: r["run_id"])
print(last["state"], last["run_id"])'
}

demo() {
    local url=http://localhost:8080 log="$AIRFLOW_HOME/standalone.log" dag state results=""
    mkdir -p "$AIRFLOW_HOME"
    if ! curl -s -o /dev/null "$url/api/v2/version"; then
        echo ">> Starting Airflow (about a minute, log: $log)"
        airflow standalone >"$log" 2>&1 &
        trap 'kill %1 2>/dev/null || true' EXIT
        for _ in $(seq 90); do
            curl -s -o /dev/null "$url/api/v2/version" && break
            sleep 2
        done
        curl -s -o /dev/null "$url/api/v2/version" || { echo "Airflow did not start, see $log"; exit 1; }
    fi

    for dag in data_quality catalog_ingestion embedding_refresh; do
        echo ">> Running $dag"
        airflow dags unpause "$dag" >/dev/null 2>&1
        airflow dags trigger "$dag" >/dev/null 2>&1
        state=running
        for _ in $(seq 120); do
            state="$(latest_run "$dag")"
            [[ "$state" == success* || "$state" == failed* ]] && break
            sleep 5
        done
        echo "   $state"
        results+="$(printf '%-20s %s' "$dag" "$state")"$'\n'
    done

    echo
    echo "Open $url and log in with:"
    cat "$AIRFLOW_HOME/simple_auth_manager_passwords.json.generated"
    echo
    read -rp "Once you are logged in, press Enter to hide the password and show the results "
    clear
    echo "=== Airflow DAG runs ==="
    printf '%s' "$results"
    python scripts/search_log_report.py 2>/dev/null
    echo
    read -rp "Airflow stays on until you press Enter here "
}

if [[ "${1:-}" != setup && ! -x "$VENV/bin/airflow" ]]; then
    echo "Run this first: bash week3.sh setup"
    exit 1
fi

cd "$PROJECT"
case "${1:-}" in
    setup)    setup ;;
    run)      airflow dags test "${2:?Give a DAG: catalog_ingestion, embedding_refresh or data_quality}" ;;
    demo)     demo ;;
    start)    airflow standalone ;;
    password) cat "$AIRFLOW_HOME/simple_auth_manager_passwords.json.generated"; echo ;;
    search)   shift; python scripts/search_products.py "$@" ;;
    report)   python scripts/search_log_report.py ;;
    *)        sed -n '2,10s/^# \{0,1\}//p' "${BASH_SOURCE[0]}" ;;
esac
