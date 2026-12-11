# Ski-Occasion-Suisse-IA
**Chatbot spécialisé dans les skis d'occasion en Suisse** (conseils, longueur, prix, sites d'achat)
 Chatbot IA Conseiller
# Version Groq (gratuit et très rapide)
# Fonctionnalités : conseiller, recherche, calculateur de longueur, estimation de prix

import os
import streamlit as st
from groq import Groq
import json

# Configuration
st.set_page_config(page_title="Ski Occasion Suisse IA", page_icon="⛷️", layout="wide")
st.title("⛷️ Ski Occasion Suisse - Conseiller IA")
st.markdown("**Chatbot spécialisé dans les skis d'occasion en Suisse** (conseils, longueur, prix, sites d'achat)")

# API Key
if "GROQ_API_KEY" not in os.environ:
    api_key = st.sidebar.text_input("Clé API Groq (gratuite sur console.groq.com)", type="password")
    if api_key:
        os.environ["GROQ_API_KEY"] = api_key
else:
    api_key = os.environ["GROQ_API_KEY"]

if not api_key:
    st.warning("Entre ta clé API Groq dans la sidebar pour commencer (gratuit : console.groq.com)")
    st.stop()

client = Groq(api_key=api_key)

# Modèle rapide et gratuit
MODEL = "llama-3.3-70b-versatile"  # ou "openai/gpt-oss-20b" selon disponibilité free tier

# --- Fonctions utilitaires (calculateurs) ---
def calculate_ski_length(height_cm: float, weight_kg: float, level: str, ski_type: str) -> dict:
    """Calcule la longueur de ski recommandée.
    level: 'debutant', 'intermediaire', 'avance', 'expert'
    ski_type: 'piste', 'allmountain', 'freeride', 'touring', 'freestyle'
    """
    # Base offsets selon niveau (cm à soustraire de la taille)
    offsets = {
        "debutant": 15,
        "intermediaire": 10,
        "avance": 7,
        "expert": 5
    }
    base = height_cm - offsets.get(level.lower(), 10)
    
    # Ajustement poids
    if weight_kg < 60:
        base -= 3
    elif weight_kg > 90:
        base += 4
    elif weight_kg > 80:
        base += 2
    
    # Ajustement type
    type_adj = {
        "piste": 0,
        "allmountain": 2,
        "freeride": 6,
        "touring": 4,
        "freestyle": -5
    }
    base += type_adj.get(ski_type.lower(), 0)
    
    recommended = round(base)
    range_min = recommended - 5
    range_max = recommended + 5
    return {
        "recommended_cm": recommended,
        "range": f"{range_min}-{range_max} cm",
        "notes": f"Pour {level} en {ski_type}. Vérifie toujours chez un pro ou en magasin."
    }

def estimate_used_price(brand: str, age_years: int, condition: str, ski_type: str, original_price_chf: float = None) -> dict:
    """Estimation prix occasion en CHF (Suisse).
    condition: 'excellent', 'bon', 'moyen', 'use'
    """
    # Multiplicateurs approximatifs basés sur marché CH (médiane ~200-350 CHF)
    age_factor = max(0.25, 1 - (age_years * 0.12))  # baisse ~12% par an
    cond_factor = {"excellent": 0.85, "bon": 0.65, "moyen": 0.45, "use": 0.30}.get(condition.lower(), 0.55)
    brand_premium = 1.2 if brand.lower() in ["stöckli", "stockli", "k2", "blizzard"] else 1.0
    type_factor = 1.1 if ski_type.lower() in ["freeride", "touring"] else 1.0
    
    if original_price_chf:
        estimated = original_price_chf * age_factor * cond_factor * brand_premium * type_factor
    else:
        # Médiane générique
        base_median = 280
        estimated = base_median * age_factor * cond_factor * brand_premium * type_factor
    
    return {
        "estimated_chf": round(estimated),
        "range_chf": f"{round(estimated*0.8)}-{round(estimated*1.2)}",
        "notes": "Estimation indicative. Prix réels varient selon région, saison et négociation. Vérifie sur trovas.ch, marko.ch, Andrist Sport, etc."
    }

# --- System prompt spécialisé Suisse ---
SYSTEM_PROMPT = """Tu es un expert conseiller en skis d'occasion en Suisse. Tu parles français (ou allemand/anglais si demandé).

Connaissances clés :
- Marché Suisse : prix en CHF. Médiane skis occasion ~200-350 CHF selon âge/état. Stöckli (marque suisse premium) plus chers. Atomic, Rossignol, Salomon, Head, Völkl, Fischer très courants.
- Sites d'achat : trovas.ch (annonces privées), marko.ch, Andrist Sport (Klosters/Davos - test skis), mardosport.ch, skiverkaufstepan.ch, gebrauchtski.ch, Facebook Marketplace, Anibis, Tutti.ch, Ricardo.
- Conseils : toujours vérifier état des carres, semelle, fixations (DIN), année. Préférer skis récents (0-5 ans) pour performance.
- Longueur : utilise les formules standard (taille -15 cm débutant, -10 intermédiaire, -5 expert, ajustements poids/type).
- Prix : baisse progressive avec l'âge, état, marque.

Quand l'utilisateur demande une longueur ou un prix, utilise les fonctions calculate_ski_length ou estimate_used_price si possible, ou calcule toi-même clairement.
Donne des conseils pratiques, sites à consulter, et avertis que les estimations sont indicatives.
Sois utile, précis et amical. Pose des questions si infos manquantes (taille, poids, niveau, type de ski, budget)."""

# Session state
if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "system", "content": SYSTEM_PROMPT}]
if "chat_display" not in st.session_state:
    st.session_state.chat_display = []

# Sidebar calculateurs
st.sidebar.header("Calculateurs intégrés")
with st.sidebar.expander("📏 Calculateur de longueur"):
    h = st.number_input("Taille (cm)", 140, 210, 175)
    w = st.number_input("Poids (kg)", 40, 150, 75)
    lvl = st.selectbox("Niveau", ["debutant", "intermediaire", "avance", "expert"])
    typ = st.selectbox("Type de ski", ["piste", "allmountain", "freeride", "touring", "freestyle"])
    if st.button("Calculer longueur"):
        res = calculate_ski_length(h, w, lvl, typ)
        st.success(f"**{res['recommended_cm']} cm** ({res['range']})\n{res['notes']}")

with st.sidebar.expander("💰 Estimation de prix"):
    br = st.text_input("Marque", "Atomic")
    age = st.number_input("Âge (années)", 0, 15, 3)
    cond = st.selectbox("État", ["excellent", "bon", "moyen", "use"])
    typ2 = st.selectbox("Type", ["piste", "allmountain", "freeride", "touring"], key="typ2")
    orig = st.number_input("Prix neuf estimé (CHF, optionnel)", 0, 2000, 0)
    if st.button("Estimer prix"):
        res = estimate_used_price(br, age, cond, typ2, orig if orig > 0 else None)
        st.success(f"**~{res['estimated_chf']} CHF** (fourchette {res['range_chf']})\n{res['notes']}")

st.sidebar.markdown("---")
st.sidebar.info("Clé Groq gratuite : [console.groq.com](https://console.groq.com)\nModèle utilisé : Llama 3.3 70B (très rapide)")

# Chat interface
for msg in st.session_state.chat_display:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if prompt := st.chat_input("Pose ta question (ex: skis 170cm intermédiaire piste budget 250 CHF)"):
    st.session_state.chat_display.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    with st.chat_message("assistant"):
        with st.spinner("Réflexion..."):
            response = client.chat.completions.create(
                model=MODEL,
                messages=st.session_state.messages,
                temperature=0.7,
                max_tokens=1024
            )
            reply = response.choices[0].message.content
            st.markdown(reply)
    
    st.session_state.messages.append({"role": "assistant", "content": reply})
    st.session_state.chat_display.append({"role": "assistant", "content": reply})

st.markdown("---")
st.caption("IA spécialisée skis d'occasion Suisse • Estimations indicatives • Vérifie toujours les annonces et fais contrôler le matériel par un pro.")
