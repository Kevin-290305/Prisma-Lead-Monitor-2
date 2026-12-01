import re
import unicodedata


def sem_acento(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    return "".join(c for c in s if not unicodedata.combining(c)).strip().lower()


def formatar_duracao(minutos: float) -> str:
    m = max(0, int(minutos))
    if m < 60:
        return f"{m} min"
    if m < 1440:
        h, r = divmod(m, 60)
        return f"{h}h{r:02d}" if r else f"{h}h"
    d, r = divmod(m, 1440)
    h = r // 60
    return f"{d}d {h}h" if h else f"{d}d"


def normalizar_numero(numero: str) -> str:
    digitos = re.sub(r"\D", "", numero or "")
    if len(digitos) in (10, 11):
        digitos = "55" + digitos
    return digitos


def dividir_mensagem(texto: str, limite: int = 3500) -> list[str]:
    if len(texto) <= limite:
        return [texto]
    partes, atual = [], ""
    for linha in texto.split("\n"):
        while len(linha) > limite:
            if atual:
                partes.append(atual)
                atual = ""
            partes.append(linha[:limite])
            linha = linha[limite:]
        candidato = f"{atual}\n{linha}" if atual else linha
        if len(candidato) > limite:
            partes.append(atual)
            atual = linha
        else:
            atual = candidato
    if atual:
        partes.append(atual)
    return partes


def limpar_markdown_whatsapp(texto: str) -> str:
    t = (texto or "").replace("\r\n", "\n")
    t = re.sub(r"\*\*(.+?)\*\*", r"*\1*", t)
    t = t.replace("**", "*")
    t = re.sub(r"__(.+?)__", r"_\1_", t)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r"\1", t)
    linhas = []
    for linha in t.split("\n"):
        m = re.match(r"^\s*#{1,6}\s*(.+?)\s*$", linha)
        if m:
            conteudo = m.group(1).strip("* ")
            linha = f"*{conteudo}*"
        if re.match(r"^\s*\|.*\|\s*$", linha):
            linha = " - ".join(c.strip() for c in linha.strip().strip("|").split("|") if c.strip() and not set(c.strip()) <= set("-:"))
            if not linha:
                continue
        linhas.append(linha)
    t = "\n".join(linhas)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()
