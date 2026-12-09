import pandas as pd

from etl.db import get_engine

engine = get_engine()
print(pd.read_sql("SELECT * FROM tes_koneksi", engine))