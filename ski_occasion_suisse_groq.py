import streamlit as st
from groq import Groq
import os

# Configuration de la page
st.set_page_config(
    page_title="Ski Occasion Suisse IA",
    page_icon="⛷️",
    layout="wide"
)

# Titre
st.title("⛷️ Ski Occasion Suisse – Conseiller IA")
st.markdown("Chatbot spécialisé dans les skis d'occasion en Suisse + outils pratiques")

# Sidebar : Clé API + Calculateurs
with st.sidebar:
    st.header("Configuration")
    api_key = st.text_input("Clé API Groq", type="password", help="Obtiens ta clé gratuite sur console.groq.com")
    
    st.divider()
    st.header("📏 Calculateur de longueur")
    
    taille = st.number_input("Taille (cm)", min_value=140, max_value=210, value=175)
    poids = st.number_input("Poids (kg)", min_value=40, max_value=130, value=70)
    niveau = st.selectbox("Niveau", ["Débutant", "Intermédiaire", "Avancé", "Expert"])
    type_ski = st.selectbox("Type de ski", ["All-mountain", "Piste", "Freeride / Hors-piste", "Randonnée"])
    
    if st.button("Calculer la longueur"):
        # Formule approximative
        base = taille - 10
        if niveau == "Débutant":
            base -= 10
        elif niveau == "Intermédiaire":
            base -= 5
        elif niveau == "Expert":
            base += 5
        
        if poids > 85:
            base += 3
        elif poids < 60:
            base -= 3
            
        if type_ski == "Freeride / Hors-piste":
            base += 5
        elif type_ski == "Randonnée":
            base -= 5
            
        st.success(f"Longueur recommandée : **{int(base)} cm** (±5 cm)")
    
    st.divider()
    st.header("💰 Estimation de prix")
    
    marque = st.selectbox("Marque", ["Stöckli", "Völkl", "Atomic", "Salomon", "Rossignol", "Head", "Fischer", "Autre"])
    annee = st.slider("Année", 2015, 2026, 2022)
    etat = st.selectbox("État", ["Neuf / Comme neuf", "Très bon", "Bon", "Correct", "À réparer"])
    longueur_ski = st.number_input("Longueur du ski (cm)", 140, 200, 170)
    
    if st.button("Estimer le prix"):
        # Prix de base en CHF
        prix_base = 350
        if marque == "Stöckli":
            prix_base = 450
        elif marque in ["Völkl", "Atomic"]:
            prix_base = 380
        
        age = 2026 - annee
        prix_base -= age * 35
        
        if etat == "Neuf / Comme neuf":
            prix_base *= 1.1
        elif etat == "Très bon":
            prix_base *= 1.0
        elif etat == "Bon":
            prix_base *= 0.85
        elif etat == "Correct":
            prix_base *= 0.7
        else:
            prix_base *= 0.5
            
        prix_base = max(80, min(800, prix_base))
        st.success(f"Prix estimé : **{int(prix_base)} CHF** (marché suisse occasion)")

# Initialisation du client Groq
if "messages" not in st.session_state:
    st.session_state.messages = []

# Système prompt
SYSTEM_PROMPT = """Tu es un expert en skis d'occasion en Suisse. Tu connais parfaitement :
- Les sites suisses : Ricardo.ch, Anibis.ch, Facebook Marketplace, Tutti.ch, Skiinfo, Andrist Sport, etc.
- Les marques : Stöckli, Völkl, Atomic, Salomon, Rossignol, Head, Fischer, Blizzard, K2...
- Les prix en CHF selon l'année, l'état, la marque et le modèle.
- Les recommandations de longueur selon taille, poids, niveau et type de ski.
- Les conseils d'achat, vérification de l'état, fixation, carres, etc.

Réponds toujours en français, de façon claire et utile. Donne des conseils concrets et des fourchettes de prix réalistes pour le marché suisse.
Si on te demande une recherche, propose des stratégies et des sites précis."""

# Affichage de l'historique
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Input utilisateur
if prompt := st.chat_input("Pose ta question sur les skis d'occasion en Suisse..."):
    if not api_key:
        st.error("Merci d'entrer ta clé API Groq dans la barre latérale.")
    else:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        
        with st.chat_message("assistant"):
            with st.spinner("Réflexion..."):
                try:
                    client = Groq(api_key=api_key)
                    response = client.chat.completions.create(
                        model="llama-3.3-70b-versatile",
                        messages=[
                            {"role": "system", "content": SYSTEM_PROMPT},
                            *[{"role": m["role"], "content": m["content"]} for m in st.session_state.messages]
                        ],
                        temperature=0.7,
                        max_tokens=1024
                    )
                    reply = response.choices[0].message.content
                    st.markdown(reply)
                    st.session_state.messages.append({"role": "assistant", "content": reply})
                except Exception as e:
                    st.error(f"Erreur : {str(e)}")
