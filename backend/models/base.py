from datetime import datetime
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Tüm ORM modelleri için temel DeclarativeBase sınıfı."""
    pass
