"""Fila de posts em CSV: leitura, validação e seleção do que está na hora de postar."""
import csv
import datetime as dt
import os
from zoneinfo import ZoneInfo

FIELDS = ["id", "data", "hora", "tipo", "imagem", "legenda", "status", "post_id", "erro"]
TIPOS = ("feed", "carrossel", "stories", "reels")
MAX_VIDEO_BYTES = 90 * 1024 * 1024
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


def tipo_of(row):
    return (row.get("tipo") or "feed").strip().lower() or "feed"


def media_names(row):
    """Nomes dos arquivos do post. Carrossel usa vários, separados por |."""
    return [n.strip() for n in row.get("imagem", "").split("|") if n.strip()]


def validate(row, media_dir):
    """Lista de problemas que impedem a publicação (vazia = ok)."""
    problems = []
    tipo = tipo_of(row)
    if tipo not in TIPOS:
        return [f"tipo desconhecido: {tipo} (use feed, carrossel, stories ou reels)"]
    caption = row.get("legenda", "")
    if tipo != "stories" and not caption.strip():
        problems.append("legenda vazia")
    if "[" in caption or "]" in caption:
        problems.append("legenda tem campo não preenchido entre colchetes, ex.: [PREÇO]")
    if len(caption) > MAX_CAPTION:
        problems.append(f"legenda com mais de {MAX_CAPTION} caracteres")
    if caption.count("#") > MAX_HASHTAGS:
        problems.append(f"mais de {MAX_HASHTAGS} hashtags")
    names = media_names(row)
    if not names:
        return problems + ["arquivo de mídia não informado"]
    if tipo in ("feed", "stories") and len(names) != 1:
        problems.append(f"{tipo} usa exatamente 1 arquivo")
    if tipo == "carrossel" and not 2 <= len(names) <= 10:
        problems.append("carrossel precisa de 2 a 10 imagens, separadas por |")
    for name in names:
        path = os.path.join(media_dir, name)
        if tipo == "reels":
            if not name.lower().endswith(".mp4"):
                problems.append("o Reels precisa ser um vídeo .mp4")
            elif not os.path.isfile(path):
                problems.append(f"vídeo não encontrado: {name}")
            elif os.path.getsize(path) > MAX_VIDEO_BYTES:
                problems.append("vídeo com mais de 90 MB (limite do repositório)")
            continue
        if not name.lower().endswith((".jpg", ".jpeg")):
            problems.append("a imagem precisa ser JPEG (.jpg)")
        elif not os.path.isfile(path):
            problems.append(f"imagem não encontrada: {name}")
        elif os.path.getsize(path) > MAX_IMAGE_BYTES:
            problems.append("imagem com mais de 8 MB")
    return problems
