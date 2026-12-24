# ════════════════════════════════════════════════════════════════════════
# MEUS AGENTES IA — HOME
# Uma entrada só: a pessoa digita o nome e a chave Groq UMA vez e usa
# o Super Agente, o n8n Fácil e o Estúdio de Vídeos sem digitar de novo.
#
# COMO PUBLICAR (Streamlit Cloud)
#   Coloque NO MESMO repositório do GitHub:
#     home.py            ← este arquivo (é o "Main file" no Streamlit Cloud)
#     super_agente.py
#     n8n_facil.py
#     appvideos.py
#     requirements.txt
#   Cada plataforma continua num arquivo separado: para atualizar uma
#   delas, basta trocar o arquivo dela no GitHub.
#
# SEGURANÇA DA CHAVE
#   O Streamlit roda no servidor: a chave fica só na memória da sessão do
#   servidor e nunca vai para o navegador nem para arquivos de memória.
# ════════════════════════════════════════════════════════════════════════
import html as _html
import os
from pathlib import Path

import requests
import streamlit as st

PASTA = Path(__file__).parent
SITE = "https://meusagentesia.com.br"
LINK_DIVULGA = "https://www.meusagentesia.com.br/ma_membro.html"

# A página é configurada aqui; as plataformas não podem mudar isso depois.
if not hasattr(st, "_home_set_page_config"):
    st._home_set_page_config = st.set_page_config
st._home_set_page_config(page_title="Meus Agentes IA", page_icon="✨", layout="wide", initial_sidebar_state="collapsed")
st.set_page_config = lambda *a, **k: None

PLATAFORMAS = {
    "super": {"arquivo": "super_agente.py", "procura": ["super_agente", "superagente", "super-agente"], "emoji": "🤖", "nome": "Super Agente IA",
              "desc": "23 especialistas de IA num só lugar: concursos, investimentos, saúde, direito, negócios, autoconhecimento e muito mais.",
              "tag": "23 agentes", "cor": "linear-gradient(135deg,#6366F1,#8B5CF6)"},
    "n8n": {"arquivo": "n8n_facil.py", "procura": ["n8n_facil", "n8nfacil", "n8n-facil", "n8n"], "emoji": "⚡", "nome": "n8n Fácil",
            "desc": "Seu servidor de automações comandado por conversa: WhatsApp, Telegram, e-mail, planilhas e vendas no automático.",
            "tag": "Automações", "cor": "linear-gradient(135deg,#EC4899,#F97316)"},
    "videos": {"arquivo": "appvideos.py", "procura": ["appvideos", "app_videos", "estudio", "studio", "video"], "emoji": "🎬", "nome": "Estúdio de Vídeos",
               "desc": "Vídeos de publicidade com IA: roteiro, cenas, narração, música e legendas prontos em minutos.",
               "tag": "Vídeos com IA", "cor": "linear-gradient(135deg,#0EA5E9,#22C55E)"},
    "jogos": {"arquivo": None, "emoji": "🎮", "nome": "Jogos", "desc": "Diversão e desafios com inteligência artificial.",
              "tag": "Em breve", "cor": "linear-gradient(135deg,#F59E0B,#EF4444)"},
}

S = st.session_state
for _k, _v in {"h_nome": "", "h_chave": "", "h_plat": None, "h_guarda": {}}.items():
    if _k not in S:
        S[_k] = _v


# ══════════════════════════════════════════════════════════════════════════
# ISOLAMENTO ENTRE PLATAFORMAS
# Ao sair de uma plataforma, os dados dela são guardados num "armário" e
# saem da sessão; ao voltar, são devolvidos. Assim uma não mexe nos dados
# da outra, mesmo que usem nomes iguais (ex.: "chat").
# ══════════════════════════════════════════════════════════════════════════
def _chaves_de_widgets():
    try:
        from streamlit.runtime.scriptrunner_utils.script_run_context import get_script_run_ctx
        estado = get_script_run_ctx().session_state._state
        return set(estado._key_id_mapper._key_id_mapping.keys())
    except Exception:
        return set()


def guardar(plat):
    widgets = _chaves_de_widgets()
    armario = {}
    for k in list(S.keys()):
        if k.startswith("h_") or k in widgets:
            continue
        armario[k] = S[k]
        del S[k]
    S.h_guarda[plat] = armario


def devolver(plat):
    for k, v in S.h_guarda.pop(plat, {}).items():
        try:
            S[k] = v
        except Exception:
            pass


def entrar_automatico(plat):
    """Passa o nome e a chave da Home para a plataforma, para ela não pedir de novo."""
    nome, chave = S.h_nome, S.h_chave
    if plat == "super":
        S["sa_usuario"], S["sa_api_key"] = nome, chave
        S["usuario"], S["api_key"] = nome, chave
        if S.get("sa_etapa", "Login") == "Login":
            S["sa_etapa"] = "Hub"
    elif plat == "n8n":
        S["u_nome"], S["u_chave"] = nome, chave
    elif plat == "videos":
        S["logado"], S["nome"], S["groq_key"] = True, nome, chave


@st.cache_resource(show_spinner=False)
def _compilar(caminho, mtime):
    texto = Path(caminho).read_text(encoding="utf-8")
    return compile(texto, caminho, "exec")


def achar_arquivo(plat):
    """Procura o arquivo da plataforma na pasta do app (e subpastas), aceitando nomes parecidos."""
    P = PLATAFORMAS[plat]
    exato = PASTA / P["arquivo"]
    if exato.exists():
        return exato
    candidatos = [c for c in PASTA.rglob("*.py") if c.resolve() != Path(__file__).resolve() and ".git" not in c.parts]
    for chave in P.get("procura", []):
        for c in candidatos:
            if chave in c.name.lower().replace(" ", "_"):
                return c
    return None


def rodar(plat):
    arq = achar_arquivo(plat)
    if arq is None:
        nomes = sorted(c.name for c in PASTA.rglob("*.py") if ".git" not in c.parts)
        st.error(f"Não encontrei o arquivo **{PLATAFORMAS[plat]['arquivo']}** no repositório do GitHub.")
        st.markdown("Coloque esse arquivo **na mesma pasta do `home.py`**, com exatamente esse nome, e recarregue a página.  \n"
                    "Arquivos .py que encontrei: " + (", ".join(f"`{n}`" for n in nomes) or "nenhum"))
        st.stop()
    caminho = str(arq)
    codigo = _compilar(caminho, os.path.getmtime(caminho))
    exec(codigo, {"__name__": "__main__", "__file__": caminho})


def abrir(plat):
    S.h_plat = plat


def voltar_inicio():
    S["h_saindo_de"] = S.h_plat
    S.h_plat = None


def sair():
    for k in list(S.keys()):
        del S[k]


# troca de plataforma: guarda os dados de quem saiu
if S.get("h_saindo_de"):
    guardar(S.pop("h_saindo_de"))


# ══════════════════════════════════════════════════════════════════════════
# VISUAL DA HOME
# ══════════════════════════════════════════════════════════════════════════
CSS_HOME = """<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;700;800&display=swap');
.stApp {background:radial-gradient(1200px 600px at 10% -10%,#EEF2FF 0%,rgba(238,242,255,0) 60%),
                   radial-gradient(900px 500px at 110% 0%,#FDF2F8 0%,rgba(253,242,248,0) 55%),#FAFAFC;}
.stApp, .stApp p, .stApp li, .stApp label, .stApp span, .stMarkdown {font-family:'Plus Jakarta Sans',sans-serif; color:#1E1B4B;}
[data-testid="stMainBlockContainer"], .block-container {max-width:1120px; padding-top:1.2rem;}
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="stExpandSidebarButton"] {display:none !important;}
[data-testid="stHeaderActionElements"] {display:none !important;}
[data-testid="stElementContainer"]:has([data-testid="stMarkdownContainer"] > style):not(:has([data-testid="stMarkdownContainer"] > :not(style))) {display:none !important;}
.h-divulga {text-align:center; margin:0 auto 18px auto; max-width:760px;}
.h-divulga p {color:#B45309 !important; font-weight:800; margin:0 0 8px 0; font-size:.95em;}
.h-divulga a, .h-divulga a:visited {display:block; color:#fff !important; font-weight:900; text-transform:uppercase; text-decoration:none;
  background:linear-gradient(90deg,#FF6A00,#FF2E8A); border:2px solid #FFC94D; border-radius:14px; padding:13px 18px;
  box-shadow:0 0 18px rgba(255,140,0,.45); letter-spacing:.02em;}
.h-marca {display:flex; align-items:center; justify-content:center; gap:10px; margin:6px 0 2px 0;}
.h-logo {width:46px; height:46px; border-radius:14px; background:linear-gradient(135deg,#6366F1,#EC4899); display:flex;
  align-items:center; justify-content:center; font-size:24px; box-shadow:0 8px 24px rgba(99,102,241,.35);}
.h-nome {font-size:1.55em; font-weight:800; letter-spacing:-.02em;}
.h-hero {text-align:center; margin:18px auto 8px auto; max-width:760px;}
.h-hero h1 {font-size:3.1em; line-height:1.05; letter-spacing:-.035em; margin:0; font-weight:800; color:#1E1B4B !important;}
.h-hero h1 span {background:linear-gradient(90deg,#6366F1,#EC4899,#F97316); -webkit-background-clip:text; background-clip:text; color:transparent !important;}
.h-hero p {font-size:1.12em; color:#5B5F7A !important; margin:14px 0 0 0;}
.h-selos {display:flex; justify-content:center; gap:10px; flex-wrap:wrap; margin:16px 0 6px 0;}
.h-selo {background:#fff; border:1px solid #E7E5F4; border-radius:30px; padding:6px 14px; font-size:.86em; font-weight:600; color:#4338CA !important;}
.st-key-h_login {background:#fff; border:1px solid #E7E5F4; border-radius:22px; padding:22px 22px 8px 22px; box-shadow:0 20px 50px rgba(30,27,75,.08);}
.st-key-h_login input {border-radius:12px !important; background:#FAFAFC !important; color:#1E1B4B !important;}
.st-key-h_login .stButton > button, .st-key-h_login .stFormSubmitButton > button {width:100%; border:none; border-radius:14px; padding:12px; font-weight:800;
  color:#fff !important; background:linear-gradient(90deg,#6366F1,#EC4899) !important; box-shadow:0 10px 24px rgba(99,102,241,.35);}
.st-key-h_login .stFormSubmitButton > button p {color:#fff !important;}
.ma-chave {background:#fff; border:1px solid #E7E5F4; border-radius:18px; padding:18px 20px; line-height:1.7; font-size:.93em; text-align:left;}
.ma-chave .ma-tit {font-weight:800 !important; font-size:1.08em; margin:0 0 4px 0;}
.ma-chave .ma-sub {font-weight:800 !important; margin:12px 0 2px 0;}
.ma-chave a {color:#4F46E5 !important; text-decoration:underline;}
.ma-chave a.ma-btn-chave, .ma-chave a.ma-btn-chave:visited {display:block; text-align:center; text-decoration:none !important; color:#fff !important;
  background:linear-gradient(90deg,#16A34A,#0EA5E9) !important; border-radius:12px; padding:11px 14px; margin:10px 0 4px 0; font-weight:800 !important;}
.ma-chave .ma-ativo {display:inline-block; margin-top:12px; background:#DCFCE7; border:1px solid #16A34A; border-radius:20px; padding:4px 14px;
  font-weight:800 !important; color:#166534 !important; letter-spacing:.04em;}
.h-ola {display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap; margin:8px 0 18px 0;}
.h-ola .t {font-size:1.9em; font-weight:800; letter-spacing:-.02em;}
.h-ola .s {color:#5B5F7A !important;}
[class*="st-key-h_card_"] {background:#fff; border:1px solid #E7E5F4; border-radius:24px; padding:22px 22px 14px 22px;
  box-shadow:0 14px 40px rgba(30,27,75,.07); transition:transform .15s ease, box-shadow .15s ease; height:100%;}
[class*="st-key-h_card_"]:hover {transform:translateY(-3px); box-shadow:0 22px 50px rgba(30,27,75,.12);}
.h-ic {width:58px; height:58px; border-radius:18px; display:flex; align-items:center; justify-content:center; font-size:30px; margin-bottom:12px;}
.h-tag {display:inline-block; font-size:.74em; font-weight:800; letter-spacing:.04em; text-transform:uppercase; color:#6366F1 !important;
  background:#EEF2FF; border-radius:20px; padding:3px 10px; margin-bottom:8px;}
.h-tit {font-size:1.35em; font-weight:800; margin:0 0 6px 0; letter-spacing:-.01em;}
.h-desc {color:#5B5F7A !important; font-size:.95em; line-height:1.55; min-height:4.6em;}
[class*="st-key-h_card_"] .stButton > button {width:100%; border-radius:14px; font-weight:800; border:none; padding:10px;
  color:#fff !important; background:#1E1B4B !important;}
[class*="st-key-h_card_"] .stButton > button p {color:#fff !important;}
[class*="st-key-h_card_"] .stButton > button:disabled {background:#E5E7EB !important; color:#6B7280 !important;}
[class*="st-key-h_card_"] .stButton > button:disabled p {color:#6B7280 !important;}
.h-rodape {text-align:center; color:#8B8FA8 !important; font-size:.85em; margin:34px 0 10px 0;}
.st-key-h_sair .stButton > button {border-radius:12px; background:#fff; border:1px solid #E7E5F4; color:#1E1B4B !important;}
@media (max-width:640px){
  .h-hero h1 {font-size:2.15em;} .h-hero p {font-size:1em;}
  [data-testid="stMainBlockContainer"], .block-container {padding-top:.6rem !important;}
  .h-desc {min-height:0;} .h-ola .t {font-size:1.45em;}
  .st-key-h_login {padding:16px 14px 4px 14px;}
}
</style>"""

CSS_BARRA = """<style>
div.st-key-h_barra.st-key-h_barra {background:#1E1B4B !important; border-radius:16px; padding:6px 10px; margin-bottom:10px; border:none !important;}
.st-key-h_barra .stButton > button {background:transparent !important; border:1px solid rgba(255,255,255,.25) !important; border-radius:12px;
  color:#fff !important; font-weight:700; min-height:2.2em; padding:2px 12px;}
div.st-key-h_barra .stButton > button p, div.st-key-h_barra p, div.st-key-h_barra span, div.st-key-h_barra .h-onde {color:#fff !important;}
.st-key-h_barra .h-onde {color:#fff !important; font-weight:800; font-size:1em; margin:0; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;}
/* no celular, a barra fica abaixo do cabeçalho do Streamlit (senão o botão não recebe o toque) */
@media (max-width:640px){ .st-key-h_barra {margin-top:3.2rem;} }
/* dentro da Home, as plataformas não mostram o botão "Compartilhe e ganhe" */
.ma-divulga, .divulga-btn, .divulga-txt {display:none !important;}
[data-testid="stElementContainer"]:has(.ma-divulga), [data-testid="stElementContainer"]:has(.divulga-btn) {display:none !important;}
</style>"""

GUIA_CHAVE = """<div class="ma-chave">
<div class="ma-tit">🔑 Crie sua chave gratuitamente</div>
Para utilizar os módulos, você precisará de uma chave gratuita da Groq, que permite o funcionamento da Inteligência Artificial.<br>
1.Acesse <a href="https://console.groq.com/keys" target="_blank" rel="noopener">console.groq.com/keys</a><br>
2.Clique em Create API Key<br>
3.Em Display Name, digite seu nome<br>
4.Clique em Submit<br>
5.Clique em Copy para copiar sua chave<br>
6.Cole a chave no campo indicado do módulo, junto com seu nome
<a class="ma-btn-chave" href="https://console.groq.com/keys" target="_blank" rel="noopener">🔑 Criar minha chave grátis →</a>
<div class="ma-sub">💡 Dicas</div>
Cada chave possui uma cota generosa de uso gratuito, renovada diariamente. Se atingir o limite, crie outra chave com outro e-mail em <a href="https://console.groq.com/keys" target="_blank" rel="noopener">console.groq.com/keys</a>.
<div class="ma-sub">😴 Agente em modo de repouso</div>
Se o módulo ficar sem uso por um tempo, aparecerá:<br>
"Zzzz — This app has gone to sleep due to inactivity. Would you like to wake it back up?"<br>
Clique em Yes, get this app back up! e aguarde alguns segundos.<br>
<span class="ma-ativo">🛡️ ACESSO ATIVO</span>
</div>"""


def divulga():
    st.markdown(f'<div class="h-divulga"><p>⭐ 97% de aprovação! Uma oportunidade para construir uma nova fonte de renda.</p>'
                f'<a href="{LINK_DIVULGA}" target="_blank" rel="noopener">📢 Compartilhe e ganhe R$ 10 a cada novo membro</a></div>',
                unsafe_allow_html=True)


def marca():
    st.markdown('<div class="h-marca"><div class="h-logo">✨</div><div class="h-nome">Meus Agentes IA</div></div>', unsafe_allow_html=True)


def chave_valida(chave):
    """Confere a chave na Groq. Se a Groq não responder, deixa entrar (a plataforma avisa depois)."""
    try:
        r = requests.get("https://api.groq.com/openai/v1/models", headers={"Authorization": f"Bearer {chave}"}, timeout=12)
    except requests.RequestException:
        return True, ""
    if r.status_code in (401, 403):
        return False, "A Groq recusou essa chave. Confira se copiou a chave inteira (começa com gsk_) ou crie uma nova."
    return True, ""


# ══════════════════════════════════════════════════════════════════════════
# 1) ENTRADA
# ══════════════════════════════════════════════════════════════════════════
if not S.h_chave:
    st.markdown(CSS_HOME, unsafe_allow_html=True)
    marca()
    st.markdown('<div class="h-hero"><h1>Sua equipe de <span>Inteligência Artificial</span>, num só lugar.</h1>'
                '<p>Agentes especialistas, automações no WhatsApp e vídeos de publicidade — tudo com uma única entrada.</p>'
                '<div class="h-selos"><span class="h-selo">🤖 23 agentes</span><span class="h-selo">⚡ Automações</span>'
                '<span class="h-selo">🎬 Vídeos com IA</span><span class="h-selo">🇧🇷 Em português</span></div></div>',
                unsafe_allow_html=True)
    _, meio, _ = st.columns([1, 1.5, 1])
    with meio:
        with st.container(key="h_login"):
            with st.form("h_form_entrar", border=False):
                nome = st.text_input("👤 Seu nome", placeholder="Como quer ser chamado?")
                chave = st.text_input("🔑 Sua chave Groq", type="password", placeholder="gsk_...", autocomplete="new-password")
                ok = st.form_submit_button("Entrar ✨")
            st.caption("Você digita a chave **uma vez só** e usa todas as plataformas.")
        if ok:
            chave = (chave or "").strip()
            if len(nome.strip()) < 2:
                st.warning("Digite seu nome.")
            elif not chave.startswith("gsk_"):
                st.warning("A chave Groq começa com **gsk_**. Confira e cole de novo.")
            else:
                with st.spinner("Conferindo sua chave…"):
                    valida, msg = chave_valida(chave)
                if not valida:
                    st.error(msg)
                else:
                    S.h_nome, S.h_chave = nome.strip(), chave
                    st.rerun()
        st.write("")
        st.markdown(GUIA_CHAVE, unsafe_allow_html=True)
    st.markdown(f'<p class="h-rodape">🔒 Sua chave fica só na memória do servidor durante o uso. · '
                f'<a href="{SITE}" target="_blank">MeusAgentesIA.com.br</a></p>', unsafe_allow_html=True)
    st.stop()


# ══════════════════════════════════════════════════════════════════════════
# 2) DENTRO DE UMA PLATAFORMA
# ══════════════════════════════════════════════════════════════════════════
if S.h_plat:
    P = PLATAFORMAS[S.h_plat]
    st.markdown(CSS_BARRA, unsafe_allow_html=True)
    with st.container(key="h_barra", horizontal=True, vertical_alignment="center", gap="small"):
        st.button("⬅ Início", key="h_voltar", on_click=voltar_inicio)
        st.markdown(f'<p class="h-onde">{P["emoji"]} {P["nome"]}</p>', unsafe_allow_html=True)
    if "h_aberta" not in S or S["h_aberta"] != S.h_plat:
        devolver(S.h_plat)
        S["h_aberta"] = S.h_plat
    entrar_automatico(S.h_plat)
    rodar(S.h_plat)
    st.stop()


# ══════════════════════════════════════════════════════════════════════════
# 3) HOME
# ══════════════════════════════════════════════════════════════════════════
S.pop("h_aberta", None)
st.markdown(CSS_HOME, unsafe_allow_html=True)
c1, c2 = st.columns([5, 1], vertical_alignment="center")
with c1:
    marca()
with c2:
    with st.container(key="h_sair"):
        st.button("🚪 Sair", on_click=sair, width="stretch", key="h_btn_sair")
primeiro = _html.escape(S.h_nome.split()[0])
st.markdown(f'<div class="h-ola"><div><div class="t">Olá, {primeiro}! 👋</div>'
            '<div class="s">Escolha onde quer trabalhar hoje. Sua chave já está conectada em tudo.</div></div></div>',
            unsafe_allow_html=True)

itens = list(PLATAFORMAS.items())
for linha in range(0, len(itens), 2):
    cols = st.columns(2, gap="medium")
    for col, (pid, p) in zip(cols, itens[linha:linha + 2]):
        with col:
            with st.container(key=f"h_card_{pid}"):
                st.markdown(f'<div class="h-ic" style="background:{p["cor"]}">{p["emoji"]}</div>'
                            f'<span class="h-tag">{p["tag"]}</span><div class="h-tit">{p["nome"]}</div>'
                            f'<div class="h-desc">{p["desc"]}</div>', unsafe_allow_html=True)
                if p["arquivo"]:
                    st.button(f"Abrir {p['nome']} →", key=f"h_abrir_{pid}", on_click=abrir, args=(pid,))
                else:
                    st.button("Em breve", key=f"h_abrir_{pid}", disabled=True)

st.markdown(f'<p class="h-rodape">Cada plataforma guarda o seu progresso: use o botão de salvar dentro dela antes de fechar a página.<br>'
            f'<a href="{SITE}" target="_blank">MeusAgentesIA.com.br</a></p>', unsafe_allow_html=True)
