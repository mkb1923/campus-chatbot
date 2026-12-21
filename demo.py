"""Install synthetic fixtures only into a separate, fresh demo DB."""

from pathlib import Path

from src.db import init_db
from src.evidence import migrate, publish, stage

HOST = "example.invalid"
ROWS = [
    ("en", "library_hours", "overview", "Library guide", "Demo · The library offers reading rooms and a help desk."),
    ("en", "library_hours", "location", "Library directory", "Demo · The library is in the North Hall."),
    ("en", "library_hours", "hours", "Library schedule", "Demo · Library hours are 09:00–18:00 on weekdays."),
    ("en", "exams", "overview", "Exam guide", "Demo · Final exams are listed in the academic calendar."),
    ("en", "scholarships", "overview", "Scholarship guide", "Demo · Scholarship applications go to student affairs."),
    ("tr", "library_hours", "overview", "Kütüphane rehberi", "Demo · Kütüphanede çalışma salonları ve danışma masası bulunur."),
    ("tr", "library_hours", "hours", "Kütüphane çalışma saatleri", "Demo · Kütüphane hafta içi 09:00–18:00 arasında açık."),
    ("tr", "library_hours", "weekend", "Hafta sonu", "Demo · Kütüphane hafta sonu 10:00–20:00 arasında açık."),
    ("tr", "library_hours", "location", "Yerleşke rehberi", "Demo · Kütüphane Kuzey Binası’nda."),
    ("tr", "exams", "overview", "Sınav rehberi", "Demo · Sınavlar akademik takvimde yer alır."),
    ("tr", "scholarships", "overview", "Burs rehberi", "Demo · Burs başvuruları öğrenci işlerine yapılır."),
    ("en", "health_center", "location", "Health centre", "Demo · Health centre reception is in South Hall."),
    ("en", "printing", "cost", "Print guide", "Demo · Printing costs 1 TL per page."),
    ("en", "printing", "location", "Print directory", "Demo · Printing is available in North Hall."),
]


def seed(conn):
    migrate(conn)
    for lang, topic, facet, title, text in ROWS:
        meta = dict(
            lang=lang, topic=topic, facet=facet, title="Demo · " + title, expires="2099-01-01", url=f"https://{HOST}/{lang}/{topic}/{facet}"
        )
        doc = stage(conn, meta, [("§ 1", text)])
        publish(conn, doc, 0, {HOST})


if __name__ == "__main__":
    target = Path("instance/demo.db")
    target.parent.mkdir(exist_ok=True)
    target.touch(exist_ok=False)
    conn = init_db(target)
    try:
        seed(conn)
    finally:
        conn.close()
