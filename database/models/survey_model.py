from datetime import datetime
from sqlalchemy import Integer, String, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column

from database.database import Base


class SurveyModel(Base):
    __tablename__ = "surveys"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    q1: Mapped[str] = mapped_column(String, nullable=False)  # Удобство бота (1-5)
    q2: Mapped[str] = mapped_column(String, nullable=False)  # Удобство интерфейса (1-5)
    q3: Mapped[str] = mapped_column(String, nullable=False)  # Стабильность (1-5)
    q4: Mapped[str] = mapped_column(String, nullable=False)  # Полезность функций (1-5)
    q5: Mapped[str] = mapped_column(String, nullable=False)  # Буду ли пользоваться (Да/Нет)
    q6: Mapped[str] = mapped_column(String, nullable=True)   # Что улучшить (необязательно)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
