"""Equipe de uma conta (imobiliária): o titular convida usuários que usam o plano dele.

- Membro: `contas/{uid}.titular = <uid do titular>`; o plano efetivo vem do titular
  (auth.com_plano_do_titular).
- Convite para quem ainda não tem cadastro: `convites/{email}` com `titular`
  (aplicado no 1º acesso por auth.carregar_conta).
- Vagas = usuários do plano − 1 (o titular) − membros − convites pendentes.
"""
from datetime import date, datetime, timedelta, timezone

from ..auth import Conta, _db
from . import contas


class ErroEquipe(ValueError):
    pass


def _membros(titular_uid: str) -> list[dict]:
    db = _db()
    ativos = [{"uid": s.id, "email": s.to_dict().get("email"), "situacao": "ativo"}
              for s in db.collection("contas").where("titular", "==", titular_uid).stream()]
    pendentes = [{"uid": None, "email": s.id, "situacao": "convidado"}
                 for s in db.collection("convites").where("titular", "==", titular_uid).stream()]
    return ativos + pendentes


def listar(titular: Conta) -> dict:
    membros = _membros(titular.uid)
    return {"usuarios": titular.usuarios, "vagas": max(0, titular.usuarios - 1 - len(membros)), "membros": membros}


def convidar(titular: Conta, email: str) -> dict:
    email = (email or "").strip().lower()
    if "@" not in email or "." not in email.split("@")[-1]:
        raise ErroEquipe("E-mail inválido.")
    if titular.titular:
        raise ErroEquipe("Só o responsável pela conta pode convidar.")
    if email == (titular.email or "").lower():
        raise ErroEquipe("Esse é o seu e-mail.")
    membros = _membros(titular.uid)
    if any((m["email"] or "").lower() == email for m in membros):
        raise ErroEquipe("Essa pessoa já está na equipe.")
    if titular.usuarios - 1 - len(membros) <= 0:
        raise ErroEquipe("Todas as vagas de usuário do plano estão em uso. Aumente o número de usuários em Meu plano.")

    db = _db()
    uid = contas.uid_por_email(email)
    snap = db.collection("contas").document(uid).get() if uid else None
    if snap is not None and snap.exists:
        dados = snap.to_dict()
        if dados.get("titular") and dados["titular"] != titular.uid:
            raise ErroEquipe("Essa pessoa já faz parte de outra equipe.")
        if dados.get("plano_id") and dados.get("validade") and str(dados["validade"])[:10] >= date.today().isoformat():
            raise ErroEquipe("Essa pessoa já tem um plano próprio ativo.")
        db.collection("contas").document(uid).set({"titular": titular.uid, "entrou_na_equipe_em": _agora()}, merge=True)
        return {"email": email, "situacao": "ativo"}
    if db.collection("convites").document(email).get().exists:
        raise ErroEquipe("Já existe um convite para esse e-mail.")
    db.collection("convites").document(email).set({
        "titular": titular.uid, "plano": "Equipe", "modulos": [], "cidades": [], "validade": None,
        "segmento": titular.segmento or "corretor", "ativo": True, "criado_em": _agora(), "criado_por": titular.email,
    })
    return {"email": email, "situacao": "convidado"}


def remover(titular: Conta, email: str) -> None:
    email = (email or "").strip().lower()
    db = _db()
    for s in db.collection("contas").where("titular", "==", titular.uid).stream():
        if (s.to_dict().get("email") or "").lower() == email:
            db.collection("contas").document(s.id).set({
                "titular": None, "plano": "Sem plano", "plano_id": None, "modulos": [], "cidades": [],
                "validade": (date.today() - timedelta(days=1)).isoformat(), "saiu_da_equipe_em": _agora(),
            }, merge=True)
            return
    convite = db.collection("convites").document(email).get()
    if convite.exists and convite.to_dict().get("titular") == titular.uid:
        db.collection("convites").document(email).delete()
        return
    raise ErroEquipe("Essa pessoa não está na sua equipe.")


def _agora() -> str:
    return datetime.now(timezone.utc).isoformat()
