"""Sample data so the app is usable on first run. Uses authentic monument photographs from app/seed_assets/
when available (falling back to generated drawings only if asset files are absent)."""
import logging
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from sqlalchemy import select

from . import storage
from .database import SessionLocal
from .models import Artifact, HeritageSite, VirtualTour

log = logging.getLogger(__name__)

SEED_ASSETS_DIR = Path(__file__).resolve().parent / "seed_assets"

SITES = [
    dict(key="pashupatinath_temple", kind="pagoda", cover_file="pashupatinath_temple.jpg",
         exhibit_file="pashupatinath_temple.jpg",
         site="Pashupatinath Temple Area", location="Kathmandu",
         period="Ancient origins; main temple rebuilt in the 17th century",
         site_desc="A sacred Hindu temple complex on the banks of the Bagmati river, part of the Kathmandu Valley World Heritage property.",
         name="Pashupatinath Temple", style="Pagoda (Newar)", loc="Pashupati, Kathmandu",
         sig="One of the most important Shiva temples in South Asia and a centre of pilgrimage.",
         bg="The temple stands on the Bagmati river bank and has been rebuilt and restored several times over the centuries."),
    dict(key="boudhanath_stupa", kind="stupa", cover_file="boudhanath_stupa.jpg",
         exhibit_file="boudhanath_stupa.jpg",
         site="Boudhanath", location="Kathmandu",
         period="Medieval", site_desc="One of the largest spherical stupas in the world and the heart of Tibetan Buddhist life in Kathmandu.",
         name="Boudhanath Stupa", style="Mandala-plan stupa", loc="Boudha, Kathmandu",
         sig="A major Buddhist pilgrimage site, recognised by the painted eyes on its tower.",
         bg="The stupa was damaged in the 2015 earthquake and was repaired in the following years."),
    dict(key="swayambhunath_stupa", kind="stupa", cover_file="swayambhunath_stupa.jpg",
         exhibit_file="swayambhunath_stupa.jpg",
         site="Swayambhunath", location="Kathmandu",
         period="Ancient origins", site_desc="A hilltop Buddhist complex overlooking the Kathmandu Valley, visited by both Buddhist and Hindu pilgrims.",
         name="Swayambhunath Stupa", style="Stupa with gilded spire", loc="Swayambhu hill, Kathmandu",
         sig="One of the oldest religious sites in the valley and a symbol of its religious harmony.",
         bg="Often called the Monkey Temple. Parts of the complex were damaged in the 2015 earthquake."),
    dict(key="nyatapola_temple", kind="pagoda", cover_file="bhaktapur_durbar_square.jpg",
         exhibit_file="nyatapola_temple.jpg",
         site="Bhaktapur Durbar Square", location="Bhaktapur",
         period="Malla period", site_desc="The old royal square of Bhaktapur, known for its temples, palace buildings and woodcarving.",
         name="Nyatapola Temple", style="Five-tiered pagoda", loc="Taumadhi Square, Bhaktapur",
         sig="The tallest pagoda temple in Nepal, famed for the guardian figures on its stairway.",
         bg="Built in the early 18th century during the Malla period."),
    dict(key="changu_narayan_temple", kind="pagoda", cover_file="changu_narayan_temple.jpg",
         exhibit_file="changu_narayan_temple.jpg",
         site="Changu Narayan", location="Bhaktapur",
         period="Licchavi period onward", site_desc="A hilltop Vishnu temple complex with some of the oldest stone inscriptions in Nepal.",
         name="Changu Narayan Temple", style="Double-roofed pagoda", loc="Changunarayan, Bhaktapur",
         sig="Regarded as one of the oldest temples in the Kathmandu Valley, rich in stone and metal sculpture.",
         bg="The site contains inscriptions from the Licchavi period and was rebuilt in its present form after a fire."),
    dict(key="krishna_mandir_patan", kind="shikhara", cover_file="krishna_mandir_patan.jpg",
         exhibit_file="krishna_mandir_patan.jpg",
         site="Patan Durbar Square", location="Lalitpur",
         period="Malla period", site_desc="The historic royal square of Patan, with temples, courtyards and the former palace.",
         name="Krishna Mandir", style="Shikhara (stone)", loc="Patan Durbar Square, Lalitpur",
         sig="A stone temple dedicated to Krishna, known for its carved friezes.",
         bg="Built in the 17th century in a style influenced by Indian shikhara architecture."),
    dict(key="hanuman_dhoka_palace", kind="palace", cover_file="hanuman_dhoka_palace.jpg",
         exhibit_file="hanuman_dhoka_palace.jpg",
         site="Kathmandu Durbar Square", location="Kathmandu",
         period="Malla and Shah periods", site_desc="The historic royal palace square of Kathmandu, a core part of the World Heritage property.",
         name="Hanuman Dhoka Palace Complex", style="Newar palace architecture", loc="Kathmandu Durbar Square",
         sig="The former royal palace complex and the ceremonial centre of the old city.",
         bg="Several buildings in the square were damaged in the 2015 earthquake and have been under restoration."),
]


def _canvas(w=900, h=600):
    y = np.linspace(0, 1, h)[:, None, None]
    top, bottom = np.array([58, 70, 74]), np.array([196, 184, 150])
    arr = (top * (1 - y) + bottom * y) * np.ones((h, w, 3))
    return Image.fromarray(arr.astype("uint8"))


def draw_placeholder(kind: str) -> Image.Image:
    img = _canvas(); d = ImageDraw.Draw(img)
    stone, dark = (92, 84, 74), (52, 47, 42)
    d.rectangle([0, 500, 900, 600], fill=(86, 92, 74))
    if kind == "pagoda":
        d.rectangle([250, 470, 650, 500], fill=stone)
        for i, (w, y) in enumerate([(360, 400), (300, 330), (240, 260), (180, 190)]):
            d.polygon([(450 - w, y + 60), (450 + w, y + 60), (450 + w * .72, y), (450 - w * .72, y)], fill=dark)
            d.rectangle([450 - w * .55, y + 60, 450 + w * .55, y + 70 + (10 if i < 3 else 40)], fill=stone)
        d.polygon([(450, 90), (430, 130), (470, 130)], fill=(205, 160, 50))
    elif kind == "stupa":
        d.rectangle([220, 450, 680, 500], fill=stone)
        d.rectangle([300, 400, 600, 450], fill=(214, 208, 196))
        d.pieslice([300, 230, 600, 570], 180, 360, fill=(226, 221, 210))
        d.rectangle([400, 190, 500, 250], fill=(205, 160, 50))
        for x in (425, 475): d.ellipse([x - 8, 205, x + 8, 217], fill=(30, 30, 30))
        d.polygon([(450, 70), (415, 190), (485, 190)], fill=(205, 160, 50))
    elif kind == "shikhara":
        d.rectangle([260, 460, 640, 500], fill=stone)
        d.rectangle([330, 300, 570, 460], fill=(120, 112, 100))
        d.polygon([(450, 90), (350, 300), (550, 300)], fill=(104, 96, 86))
        d.polygon([(450, 40), (435, 90), (465, 90)], fill=(205, 160, 50))
        for x in (360, 430, 500): d.rectangle([x, 350, x + 40, 450], fill=dark)
    else:  # palace
        d.rectangle([160, 440, 740, 500], fill=stone)
        d.rectangle([200, 260, 700, 440], fill=(134, 78, 58))
        d.polygon([(180, 270), (720, 270), (660, 200), (240, 200)], fill=dark)
        for x in range(230, 680, 70): d.rectangle([x, 300, x + 40, 400], fill=(58, 40, 32))
    return img


def _save_seed_image(filename: str, fallback_kind: str) -> str:
    asset_path = SEED_ASSETS_DIR / filename
    if asset_path.is_file():
        with Image.open(asset_path) as img:
            return storage.save_pil(img.convert("RGB"), "seed", "JPEG")
    return storage.save_pil(draw_placeholder(fallback_kind), "seed", "JPEG")


def seed_if_empty() -> None:
    with SessionLocal() as db:
        if db.scalar(select(HeritageSite.site_id).limit(1)):
            return
        log.info("Seeding heritage data...")
        sites: dict[str, HeritageSite] = {}
        saved_paths: dict[str, str] = {}
        for row in SITES:
            cover = saved_paths.get(row["cover_file"]) or _save_seed_image(row["cover_file"], row["kind"])
            saved_paths[row["cover_file"]] = cover
            exhibit_img = saved_paths.get(row["exhibit_file"]) or _save_seed_image(row["exhibit_file"], row["kind"])
            saved_paths[row["exhibit_file"]] = exhibit_img

            site = sites.get(row["site"]) or HeritageSite(name=row["site"], location=row["location"],
                                                            description=row["site_desc"], period=row["period"], cover_image=cover)
            sites[row["site"]] = site
            db.add(site); db.flush()
            db.add(Artifact(site_id=site.site_id, class_label=row["key"], category="Monument",
                            name=row["name"], historical_period=row["period"],
                            location=row["loc"], architectural_style=row["style"], cultural_significance=row["sig"],
                            historical_background=row["bg"]))
            exhibits = [{"title": row["name"], "description": row["sig"], "image_path": exhibit_img}]
            if exhibit_img != cover:
                exhibits.append({"title": row["site"], "description": row["site_desc"], "image_path": cover})
            db.add(VirtualTour(site_id=site.site_id, title=f"{row['site']} gallery",
                               description=f"A walk through the restored views of {row['site']}.",
                               config={"exhibits": exhibits}))
        db.commit()
