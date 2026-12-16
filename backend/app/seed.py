"""Sample data so the app is usable on first run. The descriptive text is SAMPLE CONTENT written for development:
verify every fact against CHIMS / Department of Archaeology sources before showing it in the final defence.
Placeholder pictures are simple generated drawings, not photographs.

Every `key` below is exactly one class of the trained recognition model (app/ai/labels.json, same order)."""
import logging

import numpy as np
from PIL import Image, ImageDraw
from sqlalchemy import select

from . import storage
from .database import SessionLocal
from .models import Artifact, HeritageSite, VirtualTour

log = logging.getLogger(__name__)

# ---- Monuments: each gets a HeritageSite, an Artifact record and a virtual tour ----
SITES = [
    dict(key="BhaktapurDurbar", kind="palace", site="Bhaktapur Durbar Square", location="Bhaktapur",
         period="Malla period", site_desc="The old royal palace square of Bhaktapur, known for its Palace of 55 Windows, the Golden Gate and many temples in Newar style.",
         name="Bhaktapur Durbar Square", style="Newar palace and temple complex", loc="Bhaktapur Durbar Square, Bhaktapur",
         sig="Part of the Kathmandu Valley World Heritage property and a showcase of Malla-period art and woodcarving.",
         bg="Several structures were damaged in the 2015 earthquake and have been under restoration."),
    dict(key="Boudhanath", kind="stupa", site="Boudhanath", location="Kathmandu",
         period="Medieval", site_desc="One of the largest spherical stupas in the world and the heart of Tibetan Buddhist life in Kathmandu.",
         name="Boudhanath Stupa", style="Mandala-plan stupa", loc="Boudha, Kathmandu",
         sig="A major Buddhist pilgrimage site, recognised by the painted eyes on its tower.",
         bg="The stupa was damaged in the 2015 earthquake and was repaired in the following years."),
    dict(key="ChanguNarayan", kind="pagoda", site="Changu Narayan", location="Bhaktapur",
         period="Licchavi period onward", site_desc="A hilltop Vishnu temple complex with some of the oldest stone inscriptions in Nepal.",
         name="Changu Narayan Temple", style="Double-roofed pagoda", loc="Changunarayan, Bhaktapur",
         sig="Regarded as one of the oldest temples in the Kathmandu Valley, rich in stone and metal sculpture.",
         bg="The site contains inscriptions from the Licchavi period and was rebuilt in its present form after a fire."),
    dict(key="HanumanDhoka", kind="palace", site="Kathmandu Durbar Square", location="Kathmandu",
         period="Malla and Shah periods", site_desc="The historic royal palace square of Kathmandu, a core part of the World Heritage property.",
         name="Hanuman Dhoka Palace Complex", style="Newar palace architecture", loc="Kathmandu Durbar Square",
         sig="The former royal palace complex and the ceremonial centre of the old city.",
         bg="Several buildings in the square were damaged in the 2015 earthquake and have been under restoration."),
    dict(key="Nyatapola", kind="pagoda", site="Taumadhi Square", location="Bhaktapur",
         period="Malla period", site_desc="A public square in Bhaktapur that is home to the Nyatapola and Bhairabnath temples.",
         name="Nyatapola Temple", style="Five-tiered pagoda", loc="Taumadhi Square, Bhaktapur",
         sig="The tallest pagoda temple in Nepal, famed for the guardian figures on its stairway.",
         bg="Built in the early 18th century during the Malla period."),
    dict(key="Pashupatinath", kind="pagoda", site="Pashupatinath Temple Area", location="Kathmandu",
         period="Ancient origins; main temple rebuilt in the 17th century",
         site_desc="A sacred Hindu temple complex on the banks of the Bagmati river, part of the Kathmandu Valley World Heritage property.",
         name="Pashupatinath Temple", style="Pagoda (Newar)", loc="Pashupati, Kathmandu",
         sig="One of the most important Shiva temples in South Asia and a centre of pilgrimage.",
         bg="The temple stands on the Bagmati river bank and has been rebuilt and restored several times over the centuries."),
    dict(key="PatanDurbar", kind="shikhara", site="Patan Durbar Square", location="Lalitpur",
         period="Malla period", site_desc="The historic royal square of Patan, with temples, courtyards and the former palace.",
         name="Patan Durbar Square", style="Newar palace square with pagoda and shikhara temples", loc="Patan Durbar Square, Lalitpur",
         sig="Known for exceptional Newar craftsmanship in wood, stone and metal, including the stone Krishna Mandir.",
         bg="Part of the Kathmandu Valley World Heritage property; the Krishna Mandir was built in the 17th century."),
    dict(key="Swayambhunath", kind="stupa", site="Swayambhunath", location="Kathmandu",
         period="Ancient origins", site_desc="A hilltop Buddhist complex overlooking the Kathmandu Valley, visited by both Buddhist and Hindu pilgrims.",
         name="Swayambhunath Stupa", style="Stupa with gilded spire", loc="Swayambhu hill, Kathmandu",
         sig="One of the oldest religious sites in the valley and a symbol of its religious harmony.",
         bg="Often called the Monkey Temple. Parts of the complex were damaged in the 2015 earthquake."),
]

# ---- Artifacts: stand-alone records (no site, no tour) ----
ARTIFACTS = [
    dict(key="Inscription", name="Historical Inscription", period="Licchavi to Malla periods",
         loc="Various sites across the Kathmandu Valley", style="Carved stone or metal inscription",
         sig="Inscriptions record royal orders, donations and religious events, and are primary sources for the history and languages of Nepal.",
         bg="Written in scripts such as Sanskrit and Nepal Bhasa on pillars, slabs and temple walls."),
    dict(key="PrayerWheel", name="Prayer Wheel", period="Traditional Buddhist practice",
         loc="Buddhist sites such as Boudhanath and Swayambhunath", style="Metal cylinder on an axle",
         sig="In Tibetan Buddhism, spinning a prayer wheel clockwise is believed to carry the same merit as reciting the mantras inside it.",
         bg="Wheels are often engraved with or filled with mantras such as Om Mani Padme Hum."),
    dict(key="Statue", name="Heritage Statue", period="Various periods",
         loc="Temples and durbar squares of the Kathmandu Valley", style="Cast metal or carved stone",
         sig="Statues of deities, guardian animals and rulers show the religious beliefs and the metal and stone craft traditions of Nepal.",
         bg="They are placed at temple entrances, courtyards and squares, many as protectors of the sacred space."),
    dict(key="TempleBell", name="Temple Bell", period="Various periods",
         loc="Temples and squares of the Kathmandu Valley", style="Cast metal bell",
         sig="Ringing a temple bell announces the worshipper to the deity; historic bells also show the casting skill of Nepali artisans.",
         bg="Large bells hang in temple courtyards and near entrances."),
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


def seed_if_empty() -> None:
    with SessionLocal() as db:
        if db.scalar(select(HeritageSite.site_id).limit(1)):
            return
        log.info("Seeding sample heritage data...")
        sites: dict[str, HeritageSite] = {}
        for row in SITES:
            site = sites.get(row["site"])
            if site is None:  # one site + one tour per place
                cover = storage.save_pil(draw_placeholder(row["kind"]), "seed", "JPEG")
                site = HeritageSite(name=row["site"], location=row["location"],
                                    description=row["site_desc"], period=row["period"], cover_image=cover)
                sites[row["site"]] = site
                db.add(site); db.flush()
                db.add(VirtualTour(site_id=site.site_id, title=f"{row['site']} gallery",
                                   description=f"A walk through the restored views of {row['site']}.",
                                   config={"exhibits": [{"title": row["name"], "description": row["sig"], "image_path": cover}]}))
            db.add(Artifact(site_id=site.site_id, class_label=row["key"], category="Monument",
                            name=row["name"], historical_period=row["period"],
                            location=row["loc"], architectural_style=row["style"], cultural_significance=row["sig"],
                            historical_background=row["bg"]))
        for row in ARTIFACTS:
            db.add(Artifact(site_id=None, class_label=row["key"], category="Artifact",
                            name=row["name"], historical_period=row["period"],
                            location=row["loc"], architectural_style=row["style"], cultural_significance=row["sig"],
                            historical_background=row["bg"]))
        db.commit()