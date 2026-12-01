r"""Acha negócios SEM site via Google Places API oficial (New) e salva em leads.csv.
Não raspa o Google Maps: usa a API oficial Text Search.

Precisa da chave em .env:  GOOGLE_PLACES_KEY=xxxxx   (veja PRECISO_DO_JOE.md)
Uso: python leads.py
Edite CIDADES e CATEGORIAS abaixo conforme a região.
"""
import csv, json, os, ssl, sys, time, urllib.request
from pathlib import Path

AQUI = Path(__file__).resolve().parent
CIDADES = ["Serra Negra SP", "Amparo SP", "Lindóia SP", "Águas de Lindóia SP",
           "Monte Alegre do Sul SP", "Socorro SP", "Itapira SP"]
CATEGORIAS = ["restaurante", "pousada", "salão de beleza", "oficina mecânica",
              "loja de roupas", "pet shop", "clínica", "lanchonete"]
ENDPOINT = "https://places.googleapis.com/v1/places:searchText"
CAMPOS = ("places.displayName,places.formattedAddress,places.nationalPhoneNumber,"
          "places.websiteUri,places.rating,places.userRatingCount,places.googleMapsUri,places.primaryType")


def chave():
    env = AQUI / ".env"
    if env.exists():
        for linha in env.read_text(encoding="utf-8").splitlines():
            if linha.startswith("GOOGLE_PLACES_KEY"):
                return linha.split("=", 1)[1].strip()
    return os.environ.get("GOOGLE_PLACES_KEY", "")


def buscar(texto, key):
    corpo = json.dumps({"textQuery": texto, "languageCode": "pt-BR", "maxResultCount": 20}).encode()
    req = urllib.request.Request(ENDPOINT, corpo, {
        "Content-Type": "application/json", "X-Goog-Api-Key": key, "X-Goog-FieldMask": CAMPOS})
    ctx = ssl.create_default_context()
    try:  # usa certificados do Windows (antivírus intercepta HTTPS)
        import certifi
        ca = Path(r"C:\Users\Usuario\fazenda-cortes\ca-windows.pem")
        if ca.exists():
            ctx.load_verify_locations(cafile=str(ca))
    except Exception:
        pass
    with urllib.request.urlopen(req, timeout=20, context=ctx) as r:
        return json.load(r).get("places", [])


def main():
    key = chave()
    if not key:
        sys.exit("Sem chave. Preencha agencia-sites\\.env com GOOGLE_PLACES_KEY=... (veja PRECISO_DO_JOE.md).")
    vistos, linhas = set(), []
    for cidade in CIDADES:
        for cat in CATEGORIAS:
            try:
                lugares = buscar(f"{cat} em {cidade}", key)
            except Exception as e:
                print(f"  erro em '{cat} {cidade}': {e}"); continue
            for p in lugares:
                if p.get("websiteUri"):          # já tem site -> pula
                    continue
                nome = p.get("displayName", {}).get("text", "").strip()
                chaveu = (nome, p.get("formattedAddress", ""))
                if not nome or chaveu in vistos:
                    continue
                vistos.add(chaveu)
                linhas.append({
                    "nome": nome, "categoria": cat, "cidade": cidade.replace(" SP", ""),
                    "telefone": p.get("nationalPhoneNumber", ""), "endereco": p.get("formattedAddress", ""),
                    "nota": str(p.get("rating", "")).replace(".", ","), "avaliacoes": p.get("userRatingCount", ""),
                    "maps": p.get("googleMapsUri", ""), "site": "", "status": "novo",
                })
            time.sleep(0.3)
        print(f"{cidade}: {len(linhas)} leads sem site até agora")
    # prioriza: nota alta + muitas avaliações (negócio vivo mas invisível)
    def nota_num(l):
        try: return float(str(l["nota"]).replace(",", "."))
        except ValueError: return 0
    linhas.sort(key=lambda l: (nota_num(l), int(l["avaliacoes"] or 0)), reverse=True)
    saida = AQUI / "leads.csv"
    with saida.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["nome", "categoria", "cidade", "telefone", "endereco",
                                          "nota", "avaliacoes", "maps", "site", "status"])
        w.writeheader(); w.writerows(linhas)
    print(f"\nPronto: {len(linhas)} leads sem site salvos em {saida}")


if __name__ == "__main__":
    main()
