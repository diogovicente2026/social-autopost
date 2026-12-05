"""Fila de posts em CSV: leitura, validação e seleção do que está na hora de postar."""
import csv
import datetime as dt
import os
from zoneinfo import ZoneInfo

FIELDS = ["id", "data", "hora", "imagem", "legenda", "status", "post_id", "erro"]
MAX_CAPTION = 2200
MAX_HASHTAGS = 30
MAX_IMAGE_BYTES = 8 * 1024 * 1024


def load(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def save(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in FIELDS})


def scheduled_at(row, tz_name):
    naive = dt.datetime.strptime(f"{row['data'].strip()} {row['hora'].strip()}", "%Y-%m-%d %H:%M")
    return naive.replace(tzinfo=ZoneInfo(tz_name))


def due_rows(rows, now, tz_name, max_delay_hours):
    """Separa os posts Aprovados que já passaram da hora: (para postar agora, perdidos por atraso)."""
    due, missed = [], []
    limit = dt.timedelta(hours=max_delay_hours)
    for r in rows:
        if r.get("status", "").strip() != "Aprovado":
            continue
        when = scheduled_at(r, tz_name)
        if when > now:
            continue
        (due if now - when <= limit else missed).append(r)
    return due, missed


def validate(row, media_dir):
    """Lista de problemas que impedem a publicação (vazia = ok)."""
    problems = []
    caption = row.get("legenda", "")
    if not caption.strip():
        problems.append("legenda vazia")
    if "[" in caption or "]" in caption:
        problems.append("legenda tem campo não preenchido entre colchetes, ex.: [PREÇO]")
    if len(caption) > MAX_CAPTION:
        problems.append(f"legenda com mais de {MAX_CAPTION} caracteres")
    if caption.count("#") > MAX_HASHTAGS:
        problems.append(f"mais de {MAX_HASHTAGS} hashtags")
    name = row.get("imagem", "").strip()
    path = os.path.join(media_dir, name)
    if not name.lower().endswith((".jpg", ".jpeg")):
        problems.append("a imagem precisa ser JPEG (.jpg)")
    elif not os.path.isfile(path):
        problems.append(f"imagem não encontrada: {name}")
    elif os.path.getsize(path) > MAX_IMAGE_BYTES:
        problems.append("imagem com mais de 8 MB")
    return problems
