"""ORM models. HeritageSite / HeritageImage / RestoredImage / VirtualTour follow the ER diagram (Fig 3.2) in the proposal;
Artifact, RestorationJob, Feedback and AdminUser support the features in the use-case diagram (Fig 3.1)."""
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class HeritageSite(Base):
    __tablename__ = "heritage_sites"
    site_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200), index=True)
    location: Mapped[str] = mapped_column(String(200), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    period: Mapped[str] = mapped_column(String(120), default="")
    cover_image: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    artifacts: Mapped[list["Artifact"]] = relationship(back_populates="site", cascade="all, delete-orphan")
    tours: Mapped[list["VirtualTour"]] = relationship(back_populates="site", cascade="all, delete-orphan")


class Artifact(Base):
    """Structured historical record returned by the information-retrieval module (Sec 4.1.6).
    `class_label` is the join key to the AI recognizer's output - it MUST match a label in app/ai/labels.json."""
    __tablename__ = "artifacts"
    artifact_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    site_id: Mapped[Optional[int]] = mapped_column(ForeignKey("heritage_sites.site_id", ondelete="SET NULL"), nullable=True)
    class_label: Mapped[Optional[str]] = mapped_column(String(120), unique=True, nullable=True, index=True)
    category: Mapped[str] = mapped_column(String(50), default="Artifact")
    name: Mapped[str] = mapped_column(String(200), index=True)
    historical_period: Mapped[str] = mapped_column(String(160), default="")
    location: Mapped[str] = mapped_column(String(200), default="")
    architectural_style: Mapped[str] = mapped_column(String(160), default="")
    cultural_significance: Mapped[str] = mapped_column(Text, default="")
    historical_background: Mapped[str] = mapped_column(Text, default="")

    site: Mapped[Optional[HeritageSite]] = relationship(back_populates="artifacts")


class HeritageImage(Base):
    __tablename__ = "heritage_images"
    image_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    site_id: Mapped[Optional[int]] = mapped_column(ForeignKey("heritage_sites.site_id", ondelete="SET NULL"), nullable=True)
    image_path: Mapped[str] = mapped_column(String(300))
    source: Mapped[str] = mapped_column(String(30), default="upload")  # upload | archive
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class RestoredImage(Base):
    __tablename__ = "restored_images"
    restored_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    image_id: Mapped[int] = mapped_column(ForeignKey("heritage_images.image_id", ondelete="CASCADE"), index=True)
    restored_path: Mapped[str] = mapped_column(String(300))
    enhanced_path: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    mask_path: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    damage_ratio: Mapped[float] = mapped_column(Float, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class RestorationJob(Base):
    __tablename__ = "restoration_jobs"
    job_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    image_id: Mapped[int] = mapped_column(ForeignKey("heritage_images.image_id", ondelete="CASCADE"))
    restored_id: Mapped[Optional[int]] = mapped_column(ForeignKey("restored_images.restored_id", ondelete="SET NULL"), nullable=True)
    artifact_id: Mapped[Optional[int]] = mapped_column(ForeignKey("artifacts.artifact_id", ondelete="SET NULL"), nullable=True)

    status: Mapped[str] = mapped_column(String(20), default="queued")  # queued | processing | done | failed
    stage: Mapped[str] = mapped_column(String(30), default="queued")
    progress: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=True)       # True when any AI component is a mock
    share_to_tour: Mapped[bool] = mapped_column(Boolean, default=False)

    recognition_label: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    top_k: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    timings: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    image: Mapped[HeritageImage] = relationship()
    restored: Mapped[Optional[RestoredImage]] = relationship()
    artifact: Mapped[Optional[Artifact]] = relationship()


class VirtualTour(Base):
    __tablename__ = "virtual_tours"
    tour_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    site_id: Mapped[int] = mapped_column(ForeignKey("heritage_sites.site_id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    tour_path: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)  # optional external/360 asset (ER diagram)
    config: Mapped[dict] = mapped_column(JSON, default=lambda: {"exhibits": []})
    published: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    site: Mapped[HeritageSite] = relationship(back_populates="tours")


class Feedback(Base):
    __tablename__ = "feedback"
    feedback_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), default="")
    email: Mapped[str] = mapped_column(String(200), default="")
    rating: Mapped[int] = mapped_column(Integer, default=5)
    message: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AdminUser(Base):
    __tablename__ = "admin_users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(200))
