import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker


# load the env variables
load_dotenv()

# base model
class Base(DeclarativeBase):
    pass

# create engine
engine = create_engine(url=os.getenv('DATABASE_URL'))

# create session locale
sessionLocale = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=True)

def get_db():
    """
    Provide a database session and close it after use.

    Args:
        None.
    Yields:
        An active SQLAlchemy session.
    """
    db = sessionLocale()
    
    try:
        yield db

    finally:
        db.close()