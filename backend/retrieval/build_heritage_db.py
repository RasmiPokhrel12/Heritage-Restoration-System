import sqlite3
import os

DB_PATH = 'heritage.db'

# class_key MUST match the folder names in dataset/ and the entries in class_names.json
HERITAGE_DATA = [
    {
        'class_key': 'BhaktapurDurbar',
        'name': 'Bhaktapur Durbar Square',
        'category': 'Monument',
        'location': 'Bhaktapur, Bagmati Province, Nepal',
        'description': 'The former royal palace complex of the Malla kings of Bhaktapur. It contains the '
                       'Palace of 55 Windows, the Golden Gate, and many temples and courtyards built in '
                       'traditional Newar architecture.',
        'cultural_significance': 'Part of the Kathmandu Valley UNESCO World Heritage Site (inscribed 1979). '
                                 'It reflects the artistic achievements of the Malla period. Several structures '
                                 'were damaged in the 2015 earthquake and have been under restoration.',
    },
    {
        'class_key': 'Boudhanath',
        'name': 'Boudhanath Stupa',
        'category': 'Monument',
        'location': 'Kathmandu, Bagmati Province, Nepal',
        'description': 'One of the largest spherical stupas in the world. A large white dome sits on a '
                       'three-level base, topped by a gilded spire with the painted eyes of the Buddha.',
        'cultural_significance': 'The center of Tibetan Buddhism in Nepal and a major pilgrimage site. It is part '
                                 'of the Kathmandu Valley UNESCO World Heritage Site (1979). The spire was damaged '
                                 'in the 2015 earthquake and later restored.',
    },
    {
        'class_key': 'ChanguNarayan',
        'name': 'Changu Narayan Temple',
        'category': 'Monument',
        'location': 'Changunarayan, Bhaktapur, Bagmati Province, Nepal',
        'description': 'A two-roofed pagoda-style temple dedicated to Lord Vishnu, standing on a hilltop. It is '
                       'known for its fine stone, wood, and metal carvings and sculptures.',
        'cultural_significance': 'Considered one of the oldest Hindu temples in the Kathmandu Valley, with '
                                 'inscriptions dating back to the Licchavi period. It is part of the Kathmandu '
                                 'Valley UNESCO World Heritage Site (1979).',
    },
    {
        'class_key': 'HanumanDhoka',
        'name': 'Hanuman Dhoka',
        'category': 'Monument',
        'location': 'Kathmandu Durbar Square, Kathmandu, Nepal',
        'description': 'The old royal palace complex of Kathmandu, named after the statue of Hanuman at its '
                       'entrance gate (dhoka means door). It consists of many courtyards, temples, and palace buildings.',
        'cultural_significance': 'Served as the seat of the Malla and Shah kings of Nepal. It is part of the '
                                 'Kathmandu Valley UNESCO World Heritage Site (1979) and is central to Nepal\'s '
                                 'royal and political history.',
    },
    {
        'class_key': 'Inscription',
        'name': 'Historical Inscription',
        'category': 'Artifact',
        'location': 'Various sites across the Kathmandu Valley, Nepal',
        'description': 'Stone or metal inscriptions carved on pillars, slabs, and temple walls, written in '
                       'scripts such as Sanskrit and Nepal Bhasa.',
        'cultural_significance': 'Inscriptions record royal orders, donations, and religious events. They are '
                                 'primary sources for understanding the history, language, and society of Nepal.',
    },
    {
        'class_key': 'Nyatapola',
        'name': 'Nyatapola Temple',
        'category': 'Monument',
        'location': 'Taumadhi Square, Bhaktapur, Nepal',
        'description': 'A five-storey pagoda temple built in 1702 by King Bhupatindra Malla. It stands on five '
                       'stepped plinths guarded by pairs of stone figures, each said to be stronger than the one below.',
        'cultural_significance': 'The tallest pagoda temple in Nepal and a masterpiece of Newar architecture. It '
                                 'is dedicated to the goddess Siddhi Lakshmi and is known for surviving major earthquakes.',
    },
    {
        'class_key': 'Pashupatinath',
        'name': 'Pashupatinath Temple',
        'category': 'Monument',
        'location': 'Banks of the Bagmati River, Kathmandu, Nepal',
        'description': 'A large Hindu temple complex dedicated to Lord Shiva, with a gilded pagoda-style main '
                       'temple, many shrines, and ghats along the Bagmati River.',
        'cultural_significance': 'One of the holiest Shiva temples in the world and a major pilgrimage site, '
                                 'especially during Maha Shivaratri. It is part of the Kathmandu Valley UNESCO '
                                 'World Heritage Site (1979).',
    },
    {
        'class_key': 'PatanDurbar',
        'name': 'Patan Durbar Square',
        'category': 'Monument',
        'location': 'Patan (Lalitpur), Bagmati Province, Nepal',
        'description': 'The royal palace square of the Malla kings of Patan, containing temples such as Krishna '
                       'Mandir, along with palace courtyards and the Patan Museum.',
        'cultural_significance': 'Known for exceptional Newar craftsmanship in wood, stone, and metal. It is part '
                                 'of the Kathmandu Valley UNESCO World Heritage Site (1979).',
    },
    {
        'class_key': 'PrayerWheel',
        'name': 'Prayer Wheel',
        'category': 'Artifact',
        'location': 'Buddhist sites across Nepal, such as Boudhanath and Swayambhunath',
        'description': 'A cylinder, often of metal and engraved or filled with mantras such as "Om Mani Padme '
                       'Hum", mounted on an axle so that it can be spun by hand.',
        'cultural_significance': 'In Tibetan Buddhism, spinning a prayer wheel clockwise is believed to have the '
                                 'same spiritual effect as reciting the mantras inside it.',
    },
    {
        'class_key': 'Statue',
        'name': 'Heritage Statue',
        'category': 'Artifact',
        'location': 'Temples and durbar squares across the Kathmandu Valley, Nepal',
        'description': 'Metal and stone statues of deities, guardian animals, and rulers placed at temple '
                       'entrances, courtyards, and squares.',
        'cultural_significance': 'These statues show the religious beliefs and the metalwork and stone-carving '
                                 'traditions of Nepal, and many serve as protectors of the sacred space.',
    },
    {
        'class_key': 'Swayambhunath',
        'name': 'Swayambhunath Stupa',
        'category': 'Monument',
        'location': 'Hilltop west of Kathmandu, Bagmati Province, Nepal',
        'description': 'An ancient stupa complex on a hill overlooking the Kathmandu Valley. It has a white dome, '
                       'a gilded spire with the eyes of the Buddha, and many shrines. It is often called the '
                       'Monkey Temple because of the monkeys living there.',
        'cultural_significance': 'One of the oldest and most important religious sites in Nepal, sacred to both '
                                 'Buddhists and Hindus. It is part of the Kathmandu Valley UNESCO World Heritage '
                                 'Site (1979).',
    },
    {
        'class_key': 'TempleBell',
        'name': 'Temple Bell',
        'category': 'Artifact',
        'location': 'Temples and squares across the Kathmandu Valley, Nepal',
        'description': 'Large cast-metal bells hung in temple courtyards and near entrances, rung by devotees '
                       'or by a striker.',
        'cultural_significance': 'Ringing a temple bell announces the worshipper to the deity and is believed to '
                                 'purify the surroundings. Historic bells also show the metal-casting skill of Nepali artisans.',
    },
]


def build_database():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute('''
        CREATE TABLE Heritage (
            heritage_id INTEGER PRIMARY KEY AUTOINCREMENT,
            class_key TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            location TEXT,
            description TEXT,
            cultural_significance TEXT
        )
    ''')

    cur.execute('''
        CREATE TABLE VirtualTour (
            tour_id INTEGER PRIMARY KEY AUTOINCREMENT,
            heritage_id INTEGER NOT NULL,
            tour_path TEXT,
            FOREIGN KEY (heritage_id) REFERENCES Heritage(heritage_id)
        )
    ''')

    for item in HERITAGE_DATA:
        cur.execute('''
            INSERT INTO Heritage (class_key, name, category, location, description, cultural_significance)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (item['class_key'], item['name'], item['category'], item['location'],
              item['description'], item['cultural_significance']))
        heritage_id = cur.lastrowid

        # Virtual tours apply to monuments only. tour_path is a placeholder until
        # the 360-degree panorama content is added in the Virtual Tour Module.
        if item['category'] == 'Monument':
            cur.execute('INSERT INTO VirtualTour (heritage_id, tour_path) VALUES (?, ?)',
                        (heritage_id, f"tours/{item['class_key']}.jpg"))

    conn.commit()

    n_heritage = cur.execute('SELECT COUNT(*) FROM Heritage').fetchone()[0]
    n_tours = cur.execute('SELECT COUNT(*) FROM VirtualTour').fetchone()[0]
    conn.close()

    print(f"Database created: {DB_PATH}")
    print(f"  Heritage records:    {n_heritage}")
    print(f"  VirtualTour records: {n_tours} (monuments only)")


if __name__ == '__main__':
    build_database()