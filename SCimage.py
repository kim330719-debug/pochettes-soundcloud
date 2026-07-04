import streamlit as st
from sentence_transformers import SentenceTransformer, util
from PIL import Image
import pickle
import os
import urllib.parse
import math

@st.cache_resource
def load_model():
    return SentenceTransformer('clip-ViT-B-32-multilingual-v1')

model = load_model()

st.title("🎵 Moteur Visuel SoundCloud (CLIP)")
st.write("Recherche locale par visuel avec liens directs vers SoundCloud.")

DATA_FILE = "memoire_locale_rapide.pkl"

if os.path.exists(DATA_FILE):
    with open(DATA_FILE, "rb") as f:
        database = pickle.load(f)
else:
    database = {}

if st.sidebar.button("🧠 Synchroniser les images téléchargées"):
    dossier_pochettes = os.path.expanduser("~/Downloads/pochettes")
    if not os.path.exists(dossier_pochettes):
        st.sidebar.error("Le dossier 'pochettes' n'existe pas.")
    else:
        fichiers = [f for f in os.listdir(dossier_pochettes) if f.endswith(('.jpg', '.jpeg', '.png'))]
        total = len(fichiers)
        if total == 0:
            st.sidebar.warning("Le dossier pochettes est vide.")
        else:
            progress_bar = st.sidebar.progress(0)
            for index, nom_f in enumerate(fichiers):
                titre = nom_f.rsplit('.', 1)[0]
                if titre in database:
                    progress_bar.progress((index + 1) / total)
                    continue
                chemin = os.path.join(dossier_pochettes, nom_f)
                try:
                    img = Image.open(chemin)
                    embedding = model.encode(img)
                    database[titre] = {"chemin_image": chemin, "embedding": embedding}
                except:
                    pass
                progress_bar.progress((index + 1) / total)
            with open(DATA_FILE, "wb") as f:
                pickle.dump(database, f)
            st.sidebar.success(f"✅ {len(database)} pochettes prêtes !")
            st.rerun()

st.sidebar.write(f"Pochettes en mémoire : **{len(database)}**")

# --- GESTION DE L'ÉTAT ET DU CHANGEMENT DE PAGES ---
if "recherche" not in st.session_state:
    st.session_state.recherche = ""
if "page_index" not in st.session_state:
    st.session_state.page_index = 0

def declencher_categorie(nom_cat):
    st.session_state.recherche = nom_cat
    st.session_state.page_index = 0
    if "select_page_direct" in st.session_state:
        st.session_state.select_page_direct = "Page 1"

def page_suivante():
    st.session_state.page_index += 12
    prochaine_page = (st.session_state.page_index // 12) + 1
    st.session_state.select_page_direct = f"Page {prochaine_page}"

def page_precedente():
    st.session_state.page_index -= 12
    prec_page = (st.session_state.page_index // 12) + 1
    st.session_state.select_page_direct = f"Page {prec_page}"

def action_selecteur_page():
    # Quand on change manuellement via la liste déroulante
    texte_page = st.session_state.select_page_direct
    num_page = int(texte_page.split(" ")[1])
    st.session_state.page_index = (num_page - 1) * 12

# --- PANNEAU DE FILTRES ET CATÉGORIES ---
st.write("### 🏷️ Catégories & Styles")

# Ligne 1 : Esthétique & Formes
cat_ligne1 = ["🌈 Coloré", "⚪ Minimaliste", "🖼️ Graphique", "🌀 Psychédélique", "📸 Photo", "🔤 Typographie"]
cols_l1 = st.columns(6)
for i, cat in enumerate(cat_ligne1):
    nom_pur = cat.split(" ", 1)[1].lower()
    if cols_l1[i].button(cat, key=f"btn_{nom_pur}", use_container_width=True):
        declencher_categorie(nom_pur)
        st.rerun()

# Ligne 2 : Ambiances & Lumières
cat_ligne2 = ["⚫ Sombre", "🏙️ Néon Cyber", "🪐 Spatial", "☀️ Lumineux", "👾 Rétro", "🪩 Club"]
cols_l2 = st.columns(6)
for i, cat in enumerate(cat_ligne2):
    nom_pur = cat.split(" ", 1)[1].lower()
    if cols_l2[i].button(cat, key=f"btn_{nom_pur}", use_container_width=True):
        declencher_categorie(nom_pur)
        st.rerun()

# Lignes 3 & 4 : COULEURS
st.write("#### 🎨 Palette de couleurs")
cat_couleurs = [
    "🔴 Rouge", "🔵 Bleu", "🟡 Jaune", "🟢 Vert", "🟠 Orange", "💗 Rose",
    "🟣 Violet", "🟤 Marron", "🪙 Gris", "🧼 Cyan", "🖤 Noir", "🏳️ Blanc"
]
cols_c1 = st.columns(6)
for i, cat in enumerate(cat_couleurs[:6]):
    nom_pur = cat.split(" ", 1)[1].lower()
    if cols_c1[i].button(cat, key=f"btn_{nom_pur}", use_container_width=True):
        declencher_categorie(f"fond {nom_pur}")
        st.rerun()

cols_c2 = st.columns(6)
for i, cat in enumerate(cat_couleurs[6:]):
    nom_pur = cat.split(" ", 1)[1].lower()
    if cols_c2[i].button(cat, key=f"btn_{nom_pur}", use_container_width=True):
        declencher_categorie(f"fond {nom_pur}")
        st.rerun()

st.write("---")

# --- 1. RECHERCHE VISUELLE ---
query = st.text_input(
    "👁️ Décris le visuel de la pochette (ou utilise les boutons rapides) :", 
    key="recherche"
)

if query != st.session_state.get("ancienne_recherche", ""):
    st.session_state.page_index = 0
    st.session_state.ancienne_recherche = query
    if "select_page_direct" in st.session_state:
        st.session_state.select_page_direct = "Page 1"

if query and database:
    query_embedding = model.encode(query)
    results = []
    
    for title, info in database.items():
        if info.get("embedding") is not None:
            score = util.cos_sim(query_embedding, info["embedding"]).item()
            pourcentage = int(score * 100)
            
            # Filtre de pertinence
            if pourcentage >= 20:
                results.append((score, title, info))
                
    results.sort(key=lambda x: x[0], reverse=True)
    
    if results:
        total_resultats = len(results)
        total_pages = math.ceil(total_resultats / 12)
        
        start = st.session_state.page_index
        end = start + 12
        pochettes_page = results[start:end]
        page_actuelle = (start // 12) + 1
        
        st.subheader(f"🎯 Résultats {start + 1} à {min(end, total_resultats)} sur {total_resultats} pertinents pour '{query}' :")
        
        cols = st.columns(3)
        for idx, (score, title, info) in enumerate(pochettes_page):
            col = cols[idx % 3]
            with col:
                lien_soundcloud = f"https://soundcloud.com/search?q={urllib.parse.quote(title)}"
                st.markdown(f"**{start + idx + 1}. [{title[:25]}...]({lien_soundcloud})**")
                st.image(info["chemin_image"], use_container_width=True)
                
                pourcentage = int(score * 100)
                if pourcentage >= 28:
                    mention = "🔥 Correspondance parfaite !"
                elif pourcentage >= 24:
                    mention = "🎯 Très probable"
                else:
                    mention = "🔍 Piste intéressante"
                    
                st.caption(mention)
                st.write("[➡️ SoundCloud]({})".format(lien_soundcloud))
                st.write("---")
        
        # --- BLOC DE NAVIGATION CORRIGÉ ---
        st.write("---")
        col_nav1, col_nav2, col_nav3 = st.columns([1, 2, 1])
        
        with col_nav2:
            liste_pages = [f"Page {i}" for i in range(1, total_pages + 1)]
            
            # Initialisation propre de la clé de la liste déroulante si elle n'existe pas encore
            if "select_page_direct" not in st.session_state:
                st.session_state.select_page_direct = f"Page {page_actuelle}"
                
            st.selectbox(
                f"🔢 Aller à la page (Total : {total_pages} pages) :", 
                options=liste_pages, 
                key="select_page_direct",
                on_change=action_selecteur_page
            )

        col_prev, col_spacer, col_next = st.columns([1, 4, 1])
        with col_prev:
            if start > 0:
                st.button("⬅️ Précédent", key="btn_prev_page", on_click=page_precedente, use_container_width=True)
                    
        with col_next:
            if end < total_resultats:
                st.button("Suivant ➡️", key="btn_next_page", on_click=page_suivante, use_container_width=True)
    else:
        st.warning(f"Aucune pochette ne correspond de près ou de loin à '{query}' dans ton catalogue.")

st.write("### ---")

# --- 2. VÉRIFICATION TEXTUELLE DE SÉCURITÉ ---
st.subheader("🔍 Un doute sur le titre ou l'artiste ?")
search_text = st.text_input("Entre un mot-clé (ex: Superpitcher, Hippie...) pour voir tes morceaux indexés :", key="verif_texte")

if search_text and database:
    matches = [title for title in database.keys() if search_text.lower() in title.lower()]
    if matches:
        st.write(f"🎵 {len(matches)} morceau(x) trouvé(s) :")
        cols_t = st.columns(3)
        for idx, title in enumerate(matches[:12]):
            col_t = cols_t[idx % 3]
            with col_t:
                lien_soundcloud = f"https://soundcloud.com/search?q={urllib.parse.quote(title)}"
                st.markdown(f"**[{title[:25]}...]({lien_soundcloud})**")
                st.image(database[title]["chemin_image"], use_container_width=True)
                st.write("[➡️ SoundCloud]({})".format(lien_soundcloud))
    else:
        st.info("Aucun morceau avec ce nom exact n'a été trouvé.")