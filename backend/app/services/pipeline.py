"""Orchestrates the whole AI pipeline for one uploaded image (Fig 4.1 / 4.2 of the proposal):
preprocessing -> damage detection -> restoration -> enhancement -> recognition -> information retrieval.
Runs in a background task; progress is written to the RestorationJob row so the UI can poll it."""
import logging
import time
from datetime import datetime, timezone

import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import storage
from ..ai import get_models
from ..ai.interfaces import ensure_image, ensure_mask, ensure_recognition
from ..ai.registry import load_labels
from ..config import get_settings
from ..database import SessionLocal
from ..models import Artifact, RestoredImage, RestorationJob
from .preprocessing import cap_size, preprocess

log = logging.getLogger(__name__)

STAGES = ["preprocessing", "damage_detection", "restoration", "enhancement", "recognition", "retrieval"]


def _set_stage(db: Session, job: RestorationJob, stage: str) -> None:
    job.stage = stage
    job.progress = int(STAGES.index(stage) / len(STAGES) * 100)
    db.commit()


def run_job(job_id: str) -> None:
    db = SessionLocal()
    try:
        _run(db, job_id)
    except Exception as exc:  # noqa: BLE001 - we want to surface any model failure to the UI
        log.exception("Restoration job %s failed", job_id)
        db.rollback()
        job = db.get(RestorationJob, job_id)
        if job:
            job.status, job.stage = "failed", "failed"
            job.error = f"{type(exc).__name__}: {exc}"[:500]
            job.finished_at = datetime.now(timezone.utc)
            db.commit()
    finally:
        db.close()


def _run(db: Session, job_id: str) -> None:
    s = get_settings()
    job = db.get(RestorationJob, job_id)
    models = get_models()                       # <- AI integration point (see app/ai/registry.py)
    job.status, job.is_demo = "processing", models.is_demo
    timings: dict[str, float] = {}

    def timed(stage: str, fn):
        _set_stage(db, job, stage)
        t0 = time.perf_counter()
        out = fn()
        timings[stage] = round(time.perf_counter() - t0, 3)
        return out

    original = storage.load_array(job.image.image_path)

    img = timed("preprocessing", lambda: preprocess(original, s.max_image_side))

    det = timed("damage_detection", lambda: models.damage_detector.detect(img))
    mask = ensure_mask(det.mask, img.shape[:2], "DamageDetector.detect()")
    damage_ratio = float((mask > 0).mean())

    if mask.any():
        restored = timed("restoration", lambda: models.restorer.restore(img, mask))
        restored = ensure_image(restored, "Restorer.restore()")
    else:                                       # nothing damaged -> skip inpainting (LaMa fails on empty masks)
        _set_stage(db, job, "restoration")
        restored = img

    enhanced = timed("enhancement", lambda: models.enhancer.enhance(restored))
    enhanced = cap_size(ensure_image(enhanced, "Enhancer.enhance()"), s.max_output_side)

    rec = timed("recognition", lambda: models.recognizer.recognize(enhanced))
    rec = ensure_recognition(rec, load_labels(), "Recognizer.recognize()")

    _set_stage(db, job, "retrieval")
    artifact = db.scalar(select(Artifact).where(Artifact.class_label == rec.label))
    job.share_to_tour = bool(
        job.share_to_tour
        and artifact
        and artifact.category == "Monument"
        and artifact.site
        and any(tour.published for tour in artifact.site.tours)
    )

    output_paths = {
        "restored": storage.save_array(restored, "restored", "JPEG"),
        "enhanced": storage.save_array(enhanced, "enhanced", "JPEG"),
        "mask": storage.save_array(mask, "masks", "PNG"),
    }
    for output_name, output_path in output_paths.items():
        if not storage.abs_path(output_path).is_file():
            raise FileNotFoundError(f"{output_name} output image was not written: {output_path}")

    restored_row = RestoredImage(
        image_id=job.image_id,
        restored_path=output_paths["restored"],
        enhanced_path=output_paths["enhanced"],
        mask_path=output_paths["mask"],
        damage_ratio=damage_ratio,
    )
    db.add(restored_row)
    db.flush()

    job.restored_id = restored_row.restored_id
    job.artifact_id = artifact.artifact_id if artifact else None
    job.recognition_label, job.confidence = rec.label, rec.confidence
    job.top_k = [[lbl, float(p)] for lbl, p in rec.top_k]
    job.timings = timings
    job.status, job.stage, job.progress = "done", "done", 100
    job.finished_at = datetime.now(timezone.utc)
    db.commit()
