"""Read-only endpoints used by the public website."""
from importlib.util import find_spec

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..ai.registry import get_model_sources
from ..config import get_settings
from ..database import get_db
from ..models import Artifact, Feedback, HeritageSite, RestorationJob, VirtualTour
from ..schemas import (ArtifactOut, ExhibitOut, FeedbackIn, SiteDetail, SiteOut, TourOut, TourSummary)
from ..storage import media_url

router = APIRouter()


@router.get("/health", tags=["system"])
def health(db: Session = Depends(get_db)):
    db.execute(select(1))
    return {"status": "ok", "environment": get_settings().environment}


@router.get("/ai/status", tags=["system"])
def ai_status():
    """Report configured providers and missing assets without loading model weights."""
    settings = get_settings()
    components = get_model_sources(settings)
    missing = []

    required_weights = {
        "damage_detector": "best_unet_damage_model_v3.h5",
        "enhancer": "RealESRGAN_x4plus.pth",
        "recognizer": "heritage_resnet50.keras",
    }
    for component, filename in required_weights.items():
        if components[component] == "real" and not (settings.ai_weights_dir / filename).is_file():
            missing.append(filename)
    if components["recognizer"] == "real" and not (
        settings.ai_weights_dir / "class_names.json"
    ).is_file():
        missing.append("class_names.json")
    required_modules = {
        "damage_detector": "tensorflow",
        "restorer": "simple_lama_inpainting",
        "enhancer": "py_real_esrgan",
        "recognizer": "tensorflow",
    }
    checked_modules = set()
    for component, module in required_modules.items():
        if components[component] == "real" and module not in checked_modules:
            checked_modules.add(module)
            if find_spec(module) is None:
                missing.append(f"{module} package")
    if any(mode == "mock" for mode in components.values()):
        missing.append("real providers (mock mode is test-only)")

    return {
        "is_demo": any(mode == "mock" for mode in components.values()),
        "components": components,
        "ready": not missing,
        "missing": missing,
    }


def has_monument_record(db: Session, site_id: int) -> bool:
    return db.scalar(
        select(Artifact.artifact_id)
        .where(Artifact.site_id == site_id, Artifact.category == "Monument")
        .limit(1)
    ) is not None


# ---------- sites ----------
@router.get("/sites", response_model=list[SiteOut], tags=["heritage"])
def list_sites(q: str | None = None, db: Session = Depends(get_db)):
    stmt = select(HeritageSite).order_by(HeritageSite.name)
    if q:
        stmt = stmt.where(HeritageSite.name.ilike(f"%{q}%") | HeritageSite.location.ilike(f"%{q}%"))
    return [SiteOut.from_model(s) for s in db.scalars(stmt)]


@router.get("/sites/{site_id}", response_model=SiteDetail, tags=["heritage"])
def get_site(site_id: int, db: Session = Depends(get_db)):
    s = db.get(HeritageSite, site_id)
    if not s:
        raise HTTPException(404, "Heritage site not found.")
    base = SiteOut.from_model(s).model_dump()
    return SiteDetail(**base,
                      artifacts=[ArtifactOut.from_model(a) for a in s.artifacts],
                      tours=[tour_summary(t) for t in s.tours
                             if t.published and has_monument_record(db, s.site_id)])


# ---------- artifacts ----------
@router.get("/artifacts", response_model=list[ArtifactOut], tags=["heritage"])
def list_artifacts(site_id: int | None = None, q: str | None = None, db: Session = Depends(get_db)):
    stmt = select(Artifact).order_by(Artifact.name)
    if site_id:
        stmt = stmt.where(Artifact.site_id == site_id)
    if q:
        stmt = stmt.where(Artifact.name.ilike(f"%{q}%"))
    return [ArtifactOut.from_model(a) for a in db.scalars(stmt)]


@router.get("/artifacts/{artifact_id}", response_model=ArtifactOut, tags=["heritage"])
def get_artifact(artifact_id: int, db: Session = Depends(get_db)):
    a = db.get(Artifact, artifact_id)
    if not a:
        raise HTTPException(404, "Artifact not found.")
    return ArtifactOut.from_model(a)


# ---------- tours ----------
def build_exhibits(db: Session, t: VirtualTour) -> list[ExhibitOut]:
    """Curated exhibits + restored images that visitors chose to share, for artifacts belonging to this site."""
    out = [ExhibitOut(title=e["title"], description=e.get("description", ""), image_path=e["image_path"],
                      image_url=media_url(e["image_path"]), source="curated")
           for e in (t.config or {}).get("exhibits", [])]
    stmt = (select(RestorationJob).join(Artifact, Artifact.artifact_id == RestorationJob.artifact_id)
            .where(Artifact.site_id == t.site_id, Artifact.category == "Monument",
                   RestorationJob.status == "done", RestorationJob.share_to_tour.is_(True))
            .order_by(RestorationJob.created_at.desc()).limit(6))
    for j in db.scalars(stmt):
        if j.restored:
            out.append(ExhibitOut(title=f"Restored: {j.artifact.name}", description=j.artifact.cultural_significance[:220],
                                  image_url=media_url(j.restored.enhanced_path or j.restored.restored_path), source="restoration",
                                  artifact_id=j.artifact_id))
    return out


def tour_summary(t: VirtualTour) -> TourSummary:
    return TourSummary(tour_id=t.tour_id, site_id=t.site_id, title=t.title, description=t.description,
                       published=t.published, exhibit_count=len((t.config or {}).get("exhibits", [])))


def tour_out(db: Session, t: VirtualTour) -> TourOut:
    exhibits = build_exhibits(db, t)
    return TourOut(**tour_summary(t).model_dump() | {"exhibit_count": len(exhibits)},
                   site_name=t.site.name, tour_path=t.tour_path, exhibits=exhibits)


@router.get("/tours", response_model=list[TourSummary], tags=["tours"])
def list_tours(db: Session = Depends(get_db)):
    tours = db.scalars(
        select(VirtualTour)
        .where(VirtualTour.published.is_(True))
        .order_by(VirtualTour.title)
    )
    return [
        tour_summary(t) for t in tours
        if has_monument_record(db, t.site_id)
    ]


@router.get("/tours/{tour_id}", response_model=TourOut, tags=["tours"])
def get_tour(tour_id: int, db: Session = Depends(get_db)):
    t = db.get(VirtualTour, tour_id)
    if not t or not t.published or not has_monument_record(db, t.site_id):
        raise HTTPException(404, "Virtual tour not found.")
    return tour_out(db, t)


# ---------- feedback ----------
@router.post("/feedback", status_code=201, tags=["feedback"])
def submit_feedback(body: FeedbackIn, db: Session = Depends(get_db)):
    db.add(Feedback(**body.model_dump()))
    db.commit()
    return {"ok": True}
