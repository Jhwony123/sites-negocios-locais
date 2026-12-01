r"""Monta APROVACAO.md: para cada lead com site gerado, a mensagem pronta e o link wa.me.
Nada é enviado — só prepara para o Jhow aprovar e clicar.

Uso: python aprovacao.py leads_top.csv
"""
import csv, re, sys, urllib.parse
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PREVIA_BASE = "https://jhwony123.github.io/sites-negocios-locais/sites"   # GitHub Pages (publicado)


def slug(s):
    import unicodedata
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode()  # tira acentos
    s = re.sub(r"[^\w\s-]", "", s.lower())
    return re.sub(r"[\s_-]+", "-", s).strip("-")[:50] or "negocio"


def zap(tel):
    n = re.sub(r"\D", "", tel or "")
    return n if n.startswith("55") else ("55" + n) if n else ""


def main():
    arq = Path(sys.argv[1]) if len(sys.argv) > 1 else AQUI / "leads_top.csv"
    with arq.open(encoding="utf-8-sig") as f:
        leads = list(csv.DictReader(f))
    out = ["# APROVAÇÃO — nada é enviado sem o seu OK\n",
           "Regras: máx. 20 contatos novos por dia. Quem disser não → marcar 'não contatar' para sempre.\n",
           "Publique cada prévia e troque {{PUBLICAR}} pelo link real antes de enviar.\n"]
    for i, l in enumerate(leads, 1):
        nome = l.get("nome", "").strip()
        s = slug(nome)
        previa = f"{PREVIA_BASE}/{s}/"
        nota, aval = l.get("nota", ""), l.get("avaliacoes", "")
        prova = f"nota {nota} no Google com {aval} avaliações" if nota else "um ótimo histórico no Google"
        msg = (f"Oi! Tudo bem? Vi que o {nome} tem {prova}, mas não encontrei um site de vocês na internet. "
               f"Fiz um de amostra, sem custo, só pra mostrar como ficaria: {previa} "
               f"Se gostarem, deixo tudo pronto e no ar por R$ 500, com o WhatsApp de vocês integrado. "
               f"Se não tiver interesse, é só me avisar que não mando mais nada. Abraço!")
        num = zap(l.get("telefone", ""))
        link = f"https://wa.me/{num}?text={urllib.parse.quote(msg)}" if num else "(sem telefone — não enviar)"
        out += [f"\n## {i}. {nome} — {l.get('cidade','')} ({l.get('categoria','')})",
                f"- Prova: {prova}",
                f"- Site de amostra (local): `sites/{s}/index.html`",
                f"- Prévia publicada: {previa}  ← publicar antes de enviar",
                f"- **Mensagem:** {msg}",
                f"- **Link para enviar:** {link}",
                f"- Status: [ ] aprovado  [ ] enviado  [ ] respondeu  [ ] fechou  [ ] não contatar"]
    (AQUI / "APROVACAO.md").write_text("\n".join(out), encoding="utf-8")
    print(f"APROVACAO.md pronto com {len(leads)} leads.")


if __name__ == "__main__":
    main()
