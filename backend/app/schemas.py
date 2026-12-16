from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from .storage import media_url


# ---------- Heritage sites ----------
class SiteIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    location: str = ""
    description: str = ""
    period: str = ""
    cover_image: Optional[str] = None      # storage path returned by POST /admin/uploads


class SiteOut(BaseModel):
    site_id: int
    name: str
    location: str
    description: str
    period: str
    cover_image: Optional[str]
    cover_url: Optional[str]
    artifact_count: int = 0

    @classmethod
    def from_model(cls, s) -> "SiteOut":
        return cls(site_id=s.site_id, name=s.name, location=s.location, description=s.description, period=s.period,
                   cover_image=s.cover_image, cover_url=media_url(s.cover_image), artifact_count=len(s.artifacts))


# ---------- Artifacts ----------
class ArtifactIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    site_id: Optional[int] = None
    class_label: Optional[str] = None
    category: Literal["Monument", "Artifact"] = "Artifact"
    historical_period: str = ""
    location: str = ""
    architectural_style: str = ""
    cultural_significance: str = ""
    historical_background: str = ""


class ArtifactOut(ArtifactIn):
    model_config = ConfigDict(from_attributes=True)
    artifact_id: int
    site_name: Optional[str] = None

    @classmethod
    def from_model(cls, a) -> "ArtifactOut":
        out = cls.model_validate(a)
        out.site_name = a.site.name if a.site else None
        return out


class SiteDetail(SiteOut):
    artifacts: list[ArtifactOut] = []
    tours: list["TourSummary"] = []


# ---------- Tours ----------
class ExhibitIn(BaseModel):
    title: str
    description: str = ""
    image_path: str                         # storage path


class ExhibitOut(BaseModel):
    title: str
    description: str = ""
    image_path: Optional[str] = None
    image_url: str
    source: str = "curated"                 # curated | restoration
    artifact_id: Optional[int] = None


class TourIn(BaseModel):
    site_id: int
    title: str = Field(min_length=1, max_length=200)
    description: str = ""
    tour_path: Optional[str] = None
    published: bool = True
    exhibits: list[ExhibitIn] = []


class TourSummary(BaseModel):
    tour_id: int
    site_id: int
    title: str
    description: str
    published: bool = True
    exhibit_count: int = 0


class TourOut(TourSummary):
    site_name: str
    tour_path: Optional[str] = None
    exhibits: list[ExhibitOut] = []


# ---------- Restoration jobs ----------
class RecognitionOut(BaseModel):
    label: str
    confidence: float
    top_k: list[tuple[str, float]] = []


class JobOut(BaseModel):
    job_id: str
    status: str
    stage: str
    progress: int
    is_demo: bool
    error: Optional[str] = None
    original_url: Optional[str] = None
    restored_url: Optional[str] = None
    enhanced_url: Optional[str] = None
    mask_url: Optional[str] = None
    damage_ratio: Optional[float] = None
    recognition: Optional[RecognitionOut] = None
    artifact: Optional[ArtifactOut] = None
    site: Optional[SiteOut] = None
    tours: list["TourSummary"] = Field(default_factory=list)
    timings: Optional[dict] = None
    share_to_tour: bool = False
    created_at: datetime

    @classmethod
    def from_model(cls, j) -> "JobOut":
        r = j.restored
        rec = None
        if j.recognition_label:
            rec = RecognitionOut(label=j.recognition_label, confidence=j.confidence or 0.0,
                                 top_k=[(a, b) for a, b in (j.top_k or [])])
        art = ArtifactOut.from_model(j.artifact) if j.artifact else None
        site = SiteOut.from_model(j.artifact.site) if j.artifact and j.artifact.site else None
        tours = []
        if j.artifact and j.artifact.category == "Monument" and j.artifact.site:
            tours = [
                TourSummary(
                    tour_id=t.tour_id,
                    site_id=t.site_id,
                    title=t.title,
                    description=t.description,
                    published=t.published,
                    exhibit_count=len((t.config or {}).get("exhibits", [])),
                )
                for t in j.artifact.site.tours
                if t.published
            ]
        return cls(
            job_id=j.job_id, status=j.status, stage=j.stage, progress=j.progress, is_demo=j.is_demo, error=j.error,
            original_url=media_url(j.image.image_path),
            restored_url=media_url(r.restored_path) if r else None,
            enhanced_url=media_url(r.enhanced_path) if r else None,
            mask_url=media_url(r.mask_path) if r else None,
            damage_ratio=r.damage_ratio if r else None,
            recognition=rec, artifact=art, site=site, tours=tours, timings=j.timings,
            share_to_tour=j.share_to_tour, created_at=j.created_at,
        )


# ---------- Feedback / auth ----------
class FeedbackIn(BaseModel):
    name: str = Field(default="", max_length=120)
    email: str = Field(default="", max_length=200)
    rating: int = Field(ge=1, le=5)
    message: str = Field(min_length=3, max_length=2000)


class FeedbackOut(FeedbackIn):
    model_config = ConfigDict(from_attributes=True)
    feedback_id: int
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class Stats(BaseModel):
    sites: int
    artifacts: int
    tours: int
    restorations: int
    feedback: int
    average_rating: Optional[float] = None


SiteDetail.model_rebuild()
