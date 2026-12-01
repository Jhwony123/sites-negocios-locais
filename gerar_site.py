r"""Gera um site de amostra a partir dos dados de um lead (do Google Maps).
Não inventa depoimentos, preços nem fotos do negócio: usa foto genérica marcada para troca
e só a nota/avaliações públicas reais.

Uso:
  python gerar_site.py leads.csv            -> gera um site para cada lead sem site
  python gerar_site.py --exemplo            -> gera um exemplo com dados fictícios (para ver o layout)
Saída: sites/<slug>/index.html
"""
import csv, html, re, sys, urllib.parse
from pathlib import Path

AQUI = Path(__file__).resolve().parent
TEMPLATE = (AQUI / "template" / "site.html").read_text(encoding="utf-8")
AGENCIA = "Jhow Sites"
WHATS_AGENCIA = ""   # preenchido depois; usado só no rodapé se quiser

# Paleta e conteúdo por categoria (restaurante != pousada != oficina ...)
CATS = {
    "restaurante": dict(cor="#b23a2e", cor2="#fbf0ec", secao="Cardápio", cat="Restaurante",
        chamada="Comida de verdade, feita na hora, no coração de {cidade}.",
        sobre="Um lugar para comer bem e se sentir em casa. Pratos caprichados, ambiente aconchegante e aquele atendimento que faz diferença.",
        itens=[("Pratos da casa","Feitos no dia, do jeito que todo mundo gosta."),
               ("Ambiente familiar","Espaço confortável para toda a família."),
               ("Peça pelo WhatsApp","Reserve sua mesa ou faça seu pedido.")]),
    "pousada": dict(cor="#2f6f6a", cor2="#eef5f4", secao="Acomodações", cat="Pousada",
        chamada="Seu descanso em {cidade}, com conforto e natureza.",
        sobre="Quartos aconchegantes, café da manhã caprichado e a tranquilidade que você merece. O refúgio perfeito para a sua viagem.",
        itens=[("Quartos confortáveis","Limpeza e conforto para uma boa noite."),
               ("Café da manhã","Para começar bem o dia."),
               ("Reserve pelo WhatsApp","Consulte disponibilidade e diárias.")]),
    "salão": dict(cor="#8a4b86", cor2="#f6eef6", secao="Serviços", cat="Salão de Beleza",
        chamada="Beleza e autoestima, do seu jeito, em {cidade}.",
        sobre="Cortes, cuidados e aquele momento só seu. Profissionais atenciosos para você sair daqui ainda mais bonito(a).",
        itens=[("Cabelo","Corte, coloração e tratamentos."),
               ("Cuidados","Mãos, pés e muito mais."),
               ("Agende pelo WhatsApp","Marque seu horário sem fila.")]),
    "oficina": dict(cor="#30475e", cor2="#eef1f5", secao="Serviços", cat="Oficina",
        chamada="Seu carro em boas mãos, em {cidade}.",
        sobre="Serviço honesto e bem feito, com diagnóstico claro e preço justo. Você fica sabendo o que o carro precisa, sem surpresa.",
        itens=[("Mecânica geral","Revisão, freios, suspensão e mais."),
               ("Diagnóstico","Avaliação clara antes de consertar."),
               ("Orçamento no WhatsApp","Mande o problema e peça um orçamento.")]),
    "pet": dict(cor="#2f7d4f", cor2="#eef6f0", secao="Serviços", cat="Pet Shop",
        chamada="Carinho e cuidado para o seu melhor amigo, em {cidade}.",
        sobre="Banho, tosa, produtos e tudo que o seu pet precisa, com gente que ama animais.",
        itens=[("Banho e tosa","Seu pet limpo e cheiroso."),
               ("Produtos","Ração, acessórios e brinquedos."),
               ("Agende pelo WhatsApp","Marque o banho do seu pet.")]),
    "loja": dict(cor="#b5832a", cor2="#faf3e6", secao="Produtos", cat="Loja",
        chamada="Qualidade e bom atendimento em {cidade}.",
        sobre="Produtos selecionados e um atendimento que trata você bem. Venha conferir as novidades.",
        itens=[("Variedade","Produtos escolhidos a dedo."),
               ("Bom preço","Qualidade que cabe no bolso."),
               ("Chame no WhatsApp","Tire dúvidas e reserve o seu.")]),
    "clinica": dict(cor="#276b9c", cor2="#eaf2f8", secao="Serviços", cat="Clínica",
        chamada="Cuidado com a sua saúde, com atenção e respeito, em {cidade}.",
        sobre="Atendimento humano e profissional, pensado no seu bem-estar. Agende sua consulta com facilidade.",
        itens=[("Atendimento","Profissionais atenciosos."),
               ("Estrutura","Ambiente limpo e acolhedor."),
               ("Agende pelo WhatsApp","Marque sua consulta.")]),
}
PADRAO = "loja"


def cat_de(texto):
    t = (texto or "").lower()
    for chave, alvos in {
        "restaurante": ["restaurant", "lanchon", "pizz", "bar", "fondue", "cafe", "comida", "food"],
        "pousada": ["pousada", "hotel", "hostel", "lodging", "hospeda"],
        "salão": ["salão", "salao", "beleza", "cabelele", "barbear", "barber", "hair", "estetica", "estética"],
        "oficina": ["oficina", "mecân", "mecan", "auto", "borrachar", "car_repair"],
        "pet": ["pet", "veterin", "animal"],
        "clinica": ["clinic", "clínic", "saude", "saúde", "odonto", "dent", "health", "doctor"],
        "loja": ["loja", "store", "mercado", "malha", "shop", "boutique"],
    }.items():
        if any(a in t for a in alvos):
            return chave
    return PADRAO


def slug(s):
    import unicodedata
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode()  # tira acentos
    s = re.sub(r"[^\w\s-]", "", s.lower())
    return re.sub(r"[\s_-]+", "-", s).strip("-")[:50] or "negocio"


def estrelas(nota):
    try:
        n = round(float(nota))
    except (TypeError, ValueError):
        return ""
    return "★" * n + "☆" * (5 - n)


def monta(lead: dict) -> Path:
    cat = cat_de(lead.get("categoria", ""))
    c = CATS[cat]
    cidade = lead.get("cidade") or "sua cidade"
    nome = lead.get("nome", "Seu Negócio").strip()
    tel = (lead.get("telefone") or "").strip()
    zap_num = re.sub(r"\D", "", tel)
    zap_num = zap_num if zap_num.startswith("55") else ("55" + zap_num) if zap_num else ""
    msg = urllib.parse.quote(f"Olá! Vim pelo site de {nome}. ")
    whatsapp = f"https://wa.me/{zap_num}?text={msg}" if zap_num else "#contato"
    endereco = lead.get("endereco", "").strip()
    mapa = (f'<iframe src="https://www.google.com/maps?q={urllib.parse.quote(endereco or nome+" "+cidade)}&output=embed" '
            f'width="100%" height="320" style="border:0;border-radius:16px" loading="lazy"></iframe>') if endereco or nome else ""

    itens = "".join(f'<div class="card"><h3>{html.escape(t)}</h3><p>{html.escape(d)}</p></div>' for t, d in c["itens"])

    bloco_nota = ""
    nota, aval = lead.get("nota"), lead.get("avaliacoes")
    if nota:
        link = lead.get("maps", "#")
        bloco_nota = (f'<section><div class="w"><div class="nota">'
                      f'<div class="n">{html.escape(str(nota))}</div>'
                      f'<div><div class="estrelas">{estrelas(nota)}</div>'
                      f'<div style="color:var(--mute)">{html.escape(str(aval or "0"))} avaliações no Google</div></div>'
                      f'<div style="margin-left:auto"><a href="{html.escape(link)}" target="_blank" '
                      f'style="color:var(--cor);font-weight:600">Ver no Google →</a></div></div></div></section>')

    vals = {
        "NOME": html.escape(nome), "CIDADE": html.escape(cidade), "CATEGORIA": c["cat"],
        "COR": c["cor"], "COR2": c["cor2"], "SECAO": c["secao"],
        "CHAMADA": html.escape(c["chamada"].format(cidade=cidade)),
        "SOBRE": html.escape(c["sobre"]),
        "REGIAO": " — Serra Negra e região" if "serra" not in cidade.lower() else "",
        "ITENS": itens, "ENDERECO": html.escape(endereco or "[endereço]"),
        "HORARIO": html.escape(lead.get("horario", "Seg a Sáb · [confirme seu horário]")),
        "TELEFONE": html.escape(tel or "[telefone]"),
        "MAPA": mapa, "WHATSAPP": whatsapp, "BLOCO_NOTA": bloco_nota,
        "AGENCIA": AGENCIA, "FOTO": "",
    }
    saida = TEMPLATE
    for k, v in vals.items():
        saida = saida.replace("{{" + k + "}}", str(v))
    destino = AQUI / "sites" / slug(nome)
    destino.mkdir(parents=True, exist_ok=True)
    (destino / "index.html").write_text(saida, encoding="utf-8")
    return destino / "index.html"


def main():
    if "--exemplo" in sys.argv:
        exemplo = {"nome": "Pousada Recanto da Serra", "categoria": "pousada", "cidade": "Serra Negra",
                   "telefone": "(19) 99999-0000", "endereco": "Rua das Hortênsias, 100 - Serra Negra, SP",
                   "horario": "Check-in 14h · Check-out 12h", "nota": "4,8", "avaliacoes": "212",
                   "maps": "https://maps.google.com"}
        print("Exemplo gerado:", monta(exemplo))
        return
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    arq = Path(sys.argv[1])
    with arq.open(encoding="utf-8-sig") as f:   # ignora BOM (Excel/PowerShell gravam com ele)
        leads = [l for l in csv.DictReader(f) if not (l.get("site") or l.get("website"))]
    for l in leads:
        print("Site:", monta(l))
    print(f"{len(leads)} site(s) gerado(s).")


if __name__ == "__main__":
    main()
