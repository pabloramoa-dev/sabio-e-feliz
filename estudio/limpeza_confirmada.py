"""Limpeza conservadora de Reels publicados; simulação por padrão."""
import argparse
import hashlib
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--aplicar", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    records = json.loads((root / "conteudo/publicados.json").read_text())
    fila = json.loads((root / "conteudo/fila.json").read_text())
    por_arquivo = {item.get("arquivo"): item for item in fila if item.get("arquivo")}
    cutoff = datetime.now(timezone.utc) - timedelta(days=5)
    latest = {}
    for row in records:
        name = row.get("arquivo", "")
        if not re.fullmatch(r"reels/EP-\d+\.mp4", name):
            continue
        try:
            date = datetime.fromisoformat(row["publicado_em"])
            if date.tzinfo is None:
                continue
        except (ValueError, KeyError, TypeError):
            continue
        if name not in latest or date >= latest[name][0]:
            latest[name] = (date, row)
    files = []
    for name, (date, row) in sorted(latest.items()):
        if date >= cutoff or not row.get("instagram_media_id") or row.get("ensaio"):
            continue
        item = por_arquivo.get(name)
        if not item or item.get("status") != "publicado" or item.get("instagram_media_id") != row.get("instagram_media_id") or item.get("sha256") != row.get("sha256"):
            continue
        p = root / name
        if p.is_symlink() or not p.is_file() or p.resolve().parent != root / "reels":
            continue
        with p.open("rb") as f:
            digest = hashlib.file_digest(f, "sha256").hexdigest()
        if digest != row.get("sha256"):
            continue
        files.append({"arquivo": name, "bytes": p.stat().st_size})
        if args.aplicar:
            p.unlink()
    print(json.dumps({"simulacao": not args.aplicar, "arquivos": files, "bytes": sum(x["bytes"] for x in files)}, indent=2))

if __name__ == "__main__":
    main()
