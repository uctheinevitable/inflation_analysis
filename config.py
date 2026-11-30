# SQL Server connection config for the notebooks (02-06 read views from here).
# Override via environment variables: DB_SERVER, DB_NAME, DB_DRIVER, DB_UID, DB_PWD.
# Leave DB_UID empty for Windows Authentication.
import os

DB_SERVER = os.environ.get('DB_SERVER', 'HIMANSHU\\SQLEXPRESS')
DB_NAME = os.environ.get('DB_NAME', 'inflation')
DB_DRIVER = os.environ.get('DB_DRIVER', 'ODBC Driver 17 for SQL Server')
DB_UID = os.environ.get('DB_UID', '')
DB_PWD = os.environ.get('DB_PWD', '')
DB_TRUST_SERVER_CERT = os.environ.get('DB_TRUST_SERVER_CERT', 'yes')


def odbc_connection_string(database=None):
    parts = [f'DRIVER={{{DB_DRIVER}}}', f'SERVER={DB_SERVER}',
             f'DATABASE={database or DB_NAME}', f'TrustServerCertificate={DB_TRUST_SERVER_CERT}']
    parts.append(f'UID={DB_UID};PWD={DB_PWD}' if DB_UID else 'Trusted_Connection=yes')
    return ';'.join(parts)


def sqlalchemy_url(database=None):
    driver = DB_DRIVER.replace(' ', '+')
    auth = f'{DB_UID}:{DB_PWD}@' if DB_UID else ''
    return (f'mssql+pyodbc://{auth}{DB_SERVER}/{database or DB_NAME}'
            f'?driver={driver}&TrustServerCertificate={DB_TRUST_SERVER_CERT}')
