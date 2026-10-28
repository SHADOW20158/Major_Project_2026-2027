from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker , declarative_base
# The database connection string
# "sqlite :/// ./healthcare.db" means :use SQLite , AND STORE THE 
# databse as a file called healthcare.db in the current folder.
DATABASE_URL ="sqlite:///./healthcare.db"

# The engine is the actual connection manager to the database file.
# check_same_thread =False is required for SQLite when we used with FastAPI ,
# since FastAPI can handle multiple requests using different threads

engine = create_engine(DATABASE_URL, connect_args ={"check_same_thread" : False})
# SessionLocal is a factory that creates new database "sessions" 
# think of a session as one conversation with the database
# (open it, do some work , and close it )

SessionLocal = sessionmaker(autocommit =False , autoflush= False , bind = engine)
# Base is the parent class that all our database table models
# (for e.g. Patient) will inherit from. SQLAlchemy uses this to know 
# which Python classes represnt database tables

Base = declarative_base()
