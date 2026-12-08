"""Lista os próximos Reels cuja produção ficou vencida (motor ou roteiro mudou).

O publicador recusa vídeo com recibo de produção antigo ("Motor alterado após
produção; renderizar novamente"). Sem esta checagem o canal ficou de 30/11 a
08/12 sem Reel. O vigia da fila chama este script e, se houver vencidos,
dispara "Produzir Reels (estúdio)" só para eles, antes do horário de publicar.

Saída: IDs separados por vírgula (vazio se nada a refazer).
"""
from __future__ import annotations

import sys
from pathlib import Path

# Fica fora de CODE_DIRS de propósito: scripts operacionais não podem mudar a
# assinatura do motor (isso venceria todos os Reels já produzidos).
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import config, fila
from tools.channel_ops import validate_render

PROXIMOS = 3


def vencidos(limite: int = PROXIMOS) -> list[str]:
    publicados = {p["id"] for p in fila.carregar_publicados()}
    pendentes = [
        i for i in fila.carregar_fila()
        if i.get("status") == "aprovado"
        and i.get("estilo") == fila.ESTILO_ATUAL
        and not i.get("publicado_em")
        and i.get("id") not in publicados
    ]
    # Mesma ordem do publicador (fila.proximo_episodio).
    pendentes = sorted(pendentes, key=lambda i: (i.get("prioridade", 100), i["id"]))[:limite]
    refazer = []
    for item in pendentes:
        video = config.RAIZ / item["arquivo"]
        if not video.exists():
            refazer.append(item["id"])
            continue
        try:
            validate_render(video, item, config.RAIZ)
        except ValueError as exc:
            if "renderizar novamente" in str(exc):
                refazer.append(item["id"])
    return refazer


if __name__ == "__main__":
    ids = vencidos()
    print(",".join(ids))
    print(f"vencidos: {ids or 'nenhum'}", file=sys.stderr)
