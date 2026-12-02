r"""Gera um site de amostra a partir dos dados de um lead (do Google Maps).
Não inventa depoimentos, preços nem fotos do negócio: usa foto genérica marcada para troca
e só a nota/avaliações públicas reais.

Uso:
  python gerar_site.py leads.csv            -> gera um site para cada lead sem site
  python gerar_site.py leads_top.csv        -> gera só os leads do arquivo
  python gerar_site.py --exemplo            -> gera um exemplo com dados fictícios (para ver o layout)
Saída: sites/<slug>/index.html
"""
import csv, datetime, html, re, sys, urllib.parse
from pathlib import Path

AQUI = Path(__file__).resolve().parent
TEMPLATE = (AQUI / "template" / "site.html").read_text(encoding="utf-8")
AGENCIA = "Jhow Sites"

# ícones SVG (paths) reusáveis nos cards
IC = {
    "prato": "M11 2v9a3 3 0 11-2 0V2h2zm6 0c1 1 2 3 2 6s-1 4-2 5v9h-2V2h2z",
    "casa": "M12 3l9 8h-3v10h-4v-6h-4v6H6V11H3z",
    "estrela": "M12 2l3 7h7l-5.5 4 2 7L12 16l-6.5 4 2-7L2 9h7z",
    "tesoura": "M9.6 9.6l9.4 9.4-1.4 1.4-5-5-1.3 1.3a3 3 0 11-1.4-1.4l1.3-1.3-1.3-1.3a3 3 0 11.7-2.4zM6 4a2 2 0 100 4 2 2 0 000-4zm0 12a2 2 0 100 4 2 2 0 000-4z",
    "coracao": "M12 21s-7-4.6-9.3-8.3C1 9.8 2.3 6 5.6 6 7.5 6 9 7.3 12 10c3-2.7 4.5-4 6.4-4 3.3 0 4.6 3.8 2.9 6.7C19 16.4 12 21 12 21z",
    "chave": "M14 7a5 5 0 10-4.6 5l1.6 1.6H13v2h2v2h3l2-2v-3.4L14 7zm0 0a2 2 0 110-.1z",
    "carrinho": "M7 4h14l-2 9H8L7 4zm0 0L6 2H2M9 20a1 1 0 11-2 0 1 1 0 012 0zm10 0a1 1 0 11-2 0 1 1 0 012 0z",
    "coracao-saude": "M12 21s-7-4.6-9.3-8.3C1 9.8 2.3 6 5.6 6 7.5 6 9 7.3 12 10c3-2.7 4.5-4 6.4-4 3.3 0 4.6 3.8 2.9 6.7C19 16.4 12 21 12 21z",
    "chat": "M4 4h16v12H7l-3 3V4z",
    "check": "M9 16.2l-3.5-3.5L4 14.2l5 5 11-11-1.4-1.4z",
    "mapa": "M12 2a7 7 0 00-7 7c0 5 7 13 7 13s7-8 7-13a7 7 0 00-7-7zm0 9.5A2.5 2.5 0 1112 6.5a2.5 2.5 0 010 5z",
}

# Paleta, conteúdo, ícones e FAQ por categoria
CATS = {
    "restaurante": dict(cor="#b23a2e", cor2="#fbf0ec", secao="Cardápio", cat="Restaurante",
        chamada="Comida de verdade, feita na hora, no coração de {cidade}.",
        sobre="Um lugar para comer bem e se sentir em casa. Pratos caprichados, ambiente aconchegante e aquele atendimento que faz diferença.",
        itens=[("prato","Pratos da casa","Feitos no dia, do jeito que todo mundo gosta."),
               ("casa","Ambiente familiar","Espaço confortável para toda a família."),
               ("chat","Peça pelo WhatsApp","Reserve sua mesa ou faça seu pedido.")],
        faq=[("Vocês fazem reserva?","Sim. Chame no WhatsApp e reservamos sua mesa."),
             ("Tem opção para viagem?","Fale com a gente pelo WhatsApp para combinar retirada."),
             ("Qual o horário?","O horário atualizado está logo acima, na seção Visita.")]),
    "pousada": dict(cor="#2f6f6a", cor2="#eef5f4", secao="Acomodações", cat="Pousada",
        chamada="Seu descanso em {cidade}, com conforto e natureza.",
        sobre="Quartos aconchegantes, café da manhã caprichado e a tranquilidade que você merece. O refúgio perfeito para a sua viagem.",
        itens=[("casa","Quartos confortáveis","Limpeza e conforto para uma boa noite."),
               ("estrela","Café da manhã","Para começar bem o dia."),
               ("chat","Reserve pelo WhatsApp","Consulte disponibilidade e diárias.")],
        faq=[("Como consulto disponibilidade?","Chame no WhatsApp com as datas e confirmamos na hora."),
             ("Tem café da manhã incluso?","Fale com a gente pelo WhatsApp para os detalhes da sua estadia."),
             ("Qual o horário de check-in?","O horário atualizado está na seção Visita acima.")]),
    "salão": dict(cor="#8a4b86", cor2="#f6eef6", secao="Serviços", cat="Salão de Beleza",
        chamada="Beleza e autoestima, do seu jeito, em {cidade}.",
        sobre="Cortes, cuidados e aquele momento só seu. Profissionais atenciosos para você sair daqui ainda mais bonito(a).",
        itens=[("tesoura","Cabelo","Corte, coloração e tratamentos."),
               ("coracao","Cuidados","Mãos, pés e muito mais."),
               ("chat","Agende pelo WhatsApp","Marque seu horário sem fila.")],
        faq=[("Preciso agendar?","Sim, é rapidinho pelo WhatsApp. Assim você não pega fila."),
             ("Quais serviços vocês fazem?","Fale com a gente pelo WhatsApp e montamos o que você precisa."),
             ("Qual o horário de atendimento?","O horário atualizado está na seção Visita acima.")]),
    "oficina": dict(cor="#30475e", cor2="#eef1f5", secao="Serviços", cat="Oficina",
        chamada="Seu carro em boas mãos, em {cidade}.",
        sobre="Serviço honesto e bem feito, com diagnóstico claro e preço justo. Você fica sabendo o que o carro precisa, sem surpresa.",
        itens=[("chave","Mecânica geral","Revisão, freios, suspensão e mais."),
               ("check","Diagnóstico","Avaliação clara antes de consertar."),
               ("chat","Orçamento no WhatsApp","Mande o problema e peça um orçamento.")],
        faq=[("Como peço um orçamento?","Descreva o problema pelo WhatsApp e a gente te retorna."),
             ("Vocês dão garantia?","Fale com a gente pelo WhatsApp para combinar os detalhes do serviço."),
             ("Qual o horário?","O horário atualizado está na seção Visita acima.")]),
    "pet": dict(cor="#2f7d4f", cor2="#eef6f0", secao="Serviços", cat="Pet Shop",
        chamada="Carinho e cuidado para o seu melhor amigo, em {cidade}.",
        sobre="Banho, tosa, produtos e tudo que o seu pet precisa, com gente que ama animais.",
        itens=[("coracao","Banho e tosa","Seu pet limpo e cheiroso."),
               ("carrinho","Produtos","Ração, acessórios e brinquedos."),
               ("chat","Agende pelo WhatsApp","Marque o banho do seu pet.")],
        faq=[("Preciso agendar o banho?","Sim, chame no WhatsApp e marcamos o melhor horário."),
             ("Que serviços vocês oferecem?","Fale com a gente pelo WhatsApp e combinamos o cuidado do seu pet."),
             ("Qual o horário?","O horário atualizado está na seção Visita acima.")]),
    "loja": dict(cor="#b5832a", cor2="#faf3e6", secao="Produtos", cat="Loja",
        chamada="Qualidade e bom atendimento em {cidade}.",
        sobre="Produtos selecionados e um atendimento que trata você bem. Venha conferir as novidades.",
        itens=[("carrinho","Variedade","Produtos escolhidos a dedo."),
               ("estrela","Bom atendimento","Gente que trata você bem."),
               ("chat","Chame no WhatsApp","Tire dúvidas e reserve o seu.")],
        faq=[("Vocês reservam produtos?","Sim, chame no WhatsApp e reservamos para você."),
             ("Fazem entrega?","Fale com a gente pelo WhatsApp para combinar."),
             ("Qual o horário?","O horário atualizado está na seção Visita acima.")]),
    "clinica": dict(cor="#276b9c", cor2="#eaf2f8", secao="Serviços", cat="Clínica",
        chamada="Cuidado com a sua saúde, com atenção e respeito, em {cidade}.",
        sobre="Atendimento humano e profissional, pensado no seu bem-estar. Agende sua consulta com facilidade.",
        itens=[("coracao-saude","Atendimento","Profissionais atenciosos."),
               ("check","Estrutura","Ambiente limpo e acolhedor."),
               ("chat","Agende pelo WhatsApp","Marque sua consulta.")],
        faq=[("Como agendo uma consulta?","É simples: chame no WhatsApp e marcamos seu horário."),
             ("Quais atendimentos vocês fazem?","Fale com a gente pelo WhatsApp para saber mais."),
             ("Qual o horário?","O horário atualizado está na seção Visita acima.")]),
}
PADRAO = "loja"


REGRAS = {
    "pet": ["pet", "veterin", "animal"],   # antes de pousada: "pet hotel" é pet, não hotel
    "restaurante": ["restaurant", "lanchon", "pizz", "fondue", "cafe", "comida", "food"],
    "pousada": ["pousada", "hotel", "hostel", "lodging", "hospeda"],
    "salão": ["salão", "salao", "beleza", "cabelele", "barbear", "barber", "hair", "estetica", "estética", "sobrancelha"],
    "oficina": ["oficina", "mecân", "mecan", "borrachar", "car_repair", "guincho"],
    "clinica": ["clinic", "clínic", "saude", "saúde", "odonto", "dent", "health", "doctor", "fisio", "quiro"],
    "loja": ["loja", "store", "mercado", "malha", "shop", "boutique"],
}


def _casa(t):
    for chave, alvos in REGRAS.items():
        if any(a in t for a in alvos):
            return chave
    return None


def cat_de(categoria, nome=""):
    # o campo 'categoria' vem limpo da API ("pet shop"); o nome é só desempate
    return _casa((categoria or "").lower()) or _casa((nome or "").lower()) or PADRAO


def slug(s):
    import unicodedata
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode()  # tira acentos
    s = re.sub(r"[^\w\s-]", "", s.lower())
    return re.sub(r"[\s_-]+", "-", s).strip("-")[:50] or "negocio"


def estrelas(nota):
    try:
        n = round(float(str(nota).replace(",", ".")))
    except (TypeError, ValueError):
        return ""
    return "★" * n + "☆" * (5 - n)


def svg(path):
    return f'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="{path}"/></svg>'


def monta(lead: dict) -> Path:
    cat = cat_de(lead.get("categoria", ""), lead.get("nome", ""))
    c = CATS[cat]
    cidade = lead.get("cidade") or "sua cidade"
    nome = lead.get("nome", "Seu Negócio").strip()
    tel = (lead.get("telefone") or "").strip()
    zap_num = re.sub(r"\D", "", tel)
    zap_num = zap_num if zap_num.startswith("55") else ("55" + zap_num) if zap_num else ""
    msg = urllib.parse.quote(f"Olá! Vim pelo site de {nome}. ")
    whatsapp = f"https://wa.me/{zap_num}?text={msg}" if zap_num else "#contato"
    fone_link = f"tel:+{zap_num}" if zap_num else "#contato"
    endereco = lead.get("endereco", "").strip()
    mapa = (f'<iframe src="https://www.google.com/maps?q={urllib.parse.quote(endereco or nome+" "+cidade)}&output=embed" '
            f'title="Mapa de {html.escape(nome)}" width="100%" height="340" style="border:0" loading="lazy"></iframe>') if endereco or nome else ""

    itens = "".join(
        f'<div class="card"><div class="ico">{svg(IC.get(ic, IC["check"]))}</div>'
        f'<h3>{html.escape(t)}</h3><p>{html.escape(d)}</p></div>'
        for ic, t, d in c["itens"])

    faq = "".join(
        f'<details><summary>{html.escape(q)}</summary><p>{html.escape(a)}</p></details>'
        for q, a in c["faq"])

    # barra de confiança: só fatos reais (nota pública + atendimento + cidade)
    nota, aval = lead.get("nota"), lead.get("avaliacoes")
    trust = []
    if nota:
        trust.append(f'<b>{svg(IC["estrela"])} Nota {html.escape(str(nota))} no Google</b>')
    trust.append(f'<b>{svg(IC["chat"])} Atendimento pelo WhatsApp</b>')
    trust.append(f'<b>{svg(IC["mapa"])} {html.escape(cidade)}</b>')
    trust_html = "<span>•</span>".join(trust)

    bloco_nota = ""
    if nota:
        link = lead.get("maps", "#")
        bloco_nota = (f'<section><div class="w"><div class="nota reveal">'
                      f'<div class="n">{html.escape(str(nota))}</div>'
                      f'<div><div class="estrelas">{estrelas(nota)}</div>'
                      f'<div style="color:var(--mute)">{html.escape(str(aval or "0"))} avaliações reais no Google</div></div>'
                      f'<a href="{html.escape(link)}" target="_blank" rel="noopener">Ver no Google →</a>'
                      f'</div></div></section>')

    vals = {
        "NOME": html.escape(nome), "CIDADE": html.escape(cidade),
        "CATEGORIA": c["cat"], "CATEGORIA_L": c["cat"].lower(),
        "COR": c["cor"], "COR2": c["cor2"], "SECAO": c["secao"],
        "CHAMADA": html.escape(c["chamada"].format(cidade=cidade)),
        "SOBRE": html.escape(c["sobre"]),
        "REGIAO": "", "ITENS": itens, "FAQ": faq, "TRUST": trust_html,
        "ENDERECO": html.escape(endereco or "[endereço]"),
        "HORARIO": html.escape(lead.get("horario", "Seg a Sáb · [confirme seu horário]")),
        "TELEFONE": html.escape(tel or "[telefone]"), "FONE_LINK": fone_link,
        "MAPA": mapa, "WHATSAPP": whatsapp, "BLOCO_NOTA": bloco_nota,
        "AGENCIA": AGENCIA, "FOTO": "", "ANO": str(datetime.date.today().year),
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
