"""ETAPA 10 — LIGAÇÃO À INTELIGÊNCIA ARTIFICIAL (Claude, da Anthropic)

Este é o ÚNICO ficheiro que fala com a IA. Para trocar de modelo, mude
config IA["modelo"]. Se a IA não estiver disponível, as funções devolvem
None e o sistema continua em MODO LOCAL.

Configurar:  pip install anthropic
             export ANTHROPIC_API_KEY="a-sua-chave"
"""
import json
import re

from config import configuracoes as cfg
from src.comum import logger

try:
    import anthropic
except ImportError:          # a biblioteca é opcional
    anthropic = None

_cliente = None
_motivo_indisponivel: str | None = None


def ia_disponivel() -> tuple[bool, str]:
    if not cfg.IA.get("ativa"):
        return False, "IA desligada em config (IA['ativa'] = False)"
    if anthropic is None:
        return False, "biblioteca 'anthropic' não instalada → pip install anthropic"
    if _motivo_indisponivel:
        return False, _motivo_indisponivel
    return True, f"modelo {cfg.IA['modelo']}"


def _obter_cliente():
    global _cliente
    if _cliente is None:
        _cliente = anthropic.Anthropic()   # lê ANTHROPIC_API_KEY do ambiente
    return _cliente


def perguntar(prompt: str, sistema: str | None = None) -> str | None:
    """Envia um pedido ao Claude e devolve o texto da resposta (ou None)."""
    global _motivo_indisponivel
    disponivel, motivo = ia_disponivel()
    if not disponivel:
        return None

    parametros = {
        "model": cfg.IA["modelo"],
        "max_tokens": cfg.IA["max_tokens"],
        "messages": [{"role": "user", "content": prompt}],
        "output_config": {"effort": cfg.IA["esforco"]},
    }
    if sistema:
        parametros["system"] = sistema

    try:
        cliente = _obter_cliente()
        if cfg.IA.get("usar_fallback_servidor"):
            # se o modelo recusar o pedido, a API tenta automaticamente outro modelo
            resposta = cliente.beta.messages.create(
                **parametros,
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
            )
        else:
            resposta = cliente.messages.create(**parametros)
    except anthropic.AuthenticationError:
        _motivo_indisponivel = "chave da API inválida ou em falta (ANTHROPIC_API_KEY)"
    except anthropic.RateLimitError:
        _motivo_indisponivel = "limite de pedidos atingido — tente mais tarde"
    except anthropic.APIConnectionError:
        _motivo_indisponivel = "sem ligação à internet / API"
    except anthropic.APIStatusError as e:
        _motivo_indisponivel = f"erro da API ({e.status_code}): {e.message}"
    except Exception as e:  # ex.: nenhuma credencial configurada
        _motivo_indisponivel = f"IA indisponível: {e}"
    else:
        if resposta.stop_reason == "refusal":
            logger.aviso("A IA recusou este pedido.")
            return None
        return "".join(b.text for b in resposta.content if b.type == "text").strip()

    logger.aviso(f"{_motivo_indisponivel} → a continuar em MODO LOCAL")
    return None


def extrair_json(texto: str | None):
    """Tira o JSON de dentro da resposta (mesmo que venha com ```json ... ```)."""
    if not texto:
        return None
    texto = re.sub(r"```(?:json)?", "", texto)
    inicio = min((i for i in (texto.find("{"), texto.find("[")) if i != -1), default=-1)
    if inicio == -1:
        return None
    fim = max(texto.rfind("}"), texto.rfind("]"))
    try:
        return json.loads(texto[inicio:fim + 1])
    except json.JSONDecodeError:
        return None
