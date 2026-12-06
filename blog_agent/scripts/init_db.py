from app.db import models  # noqa: F401  (registers the tables)
from app.db.session import Base, engine

Base.metadata.create_all(engine)
print("tables:", sorted(Base.metadata.tables))