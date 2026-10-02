import psycopg

def get_connection():
    return psycopg.connect(
        "dbname=fibercrm user=postgres"
    )