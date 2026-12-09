"""Genera los CSV de output/ a partir de MySQL. Un solo comando."""

from src.olist_ETL import run_etl


def main() -> None:
    print("ETL Olist: MySQL -> CSV")
    run_etl()
    print("Listo. Ahora: streamlit run dashboard/app.py")


if __name__ == "__main__":
    main()
