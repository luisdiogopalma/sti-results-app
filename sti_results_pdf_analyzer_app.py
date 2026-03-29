import streamlit as st
import pdfplumber
import json
import os

CONFIG_FILE = "infections_config.json"

# -----------------------------
# LOAD / SAVE CONFIG
# -----------------------------

def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_config(config):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)

# -----------------------------
# PDF TEXT EXTRACTION
# -----------------------------

def extract_text(pdf_file):
    text = ""
    with pdfplumber.open(pdf_file) as pdf:
        for page in pdf.pages:
            text += page.extract_text() + "\n"
    return text

# -----------------------------
# RESULT PARSING (DYNAMIC)
# -----------------------------

def extract_results(text, config):
    results = {}

    for infection, data in config.items():
        keyword = data.get("keyword", "")
        if keyword in text:
            segment = text.split(keyword)[1][:120]
            if "Positivo" in segment:
                results[infection] = "Positivo"
            elif "Negativo" in segment:
                results[infection] = "Negativo"

    return results

# -----------------------------
# UI
# -----------------------------

st.title("🧪 STI Results Assistant")

config = load_config()

# -----------------------------
# ➕ ADD / EDIT INFECTIONS
# -----------------------------

st.subheader("⚙️ Gerir Infeções")

with st.expander("Adicionar nova infeção"):
    new_name = st.text_input("Nome da infeção")
    new_keyword = st.text_input("Texto que aparece no PDF (keyword)")

    if st.button("Adicionar infeção"):
        if new_name and new_keyword:
            config[new_name] = {
                "keyword": new_keyword,
                "messages": {
                    "negative": "Resultado negativo.",
                    "positive_not_treated": "Resultado positivo. Recomendamos tratamento.",
                    "positive_treated": "Resultado positivo já tratado."
                }
            }
            save_config(config)
            st.success("Infeção adicionada!")

# -----------------------------
# ✏️ EDIT EXISTING INFECTIONS
# -----------------------------

for infection, data in config.items():
    with st.expander(f"Editar: {infection}"):
        keyword = st.text_input(f"Keyword ({infection})", data["keyword"], key=f"kw_{infection}")

        neg = st.text_area("Mensagem Negativo", data["messages"]["negative"], key=f"neg_{infection}")
        pos_nt = st.text_area("Positivo NÃO tratado", data["messages"]["positive_not_treated"], key=f"posnt_{infection}")
        pos_t = st.text_area("Positivo tratado", data["messages"]["positive_treated"], key=f"post_{infection}")

        if st.button(f"Guardar {infection}"):
            config[infection]["keyword"] = keyword
            config[infection]["messages"]["negative"] = neg
            config[infection]["messages"]["positive_not_treated"] = pos_nt
            config[infection]["messages"]["positive_treated"] = pos_t
            save_config(config)
            st.success("Guardado!")

# -----------------------------
# 📂 DRAG & DROP PDF
# -----------------------------

st.subheader("📂 Arrastar PDF")
uploaded_file = st.file_uploader("", type="pdf")

if uploaded_file:
    text = extract_text(uploaded_file)
    results = extract_results(text, config)

    st.subheader("Resultados Detetados")

    treated_status = {}

    for infection, result in results.items():
        st.write(f"**{infection}**: {result}")

        if result == "Positivo":
            treated_status[infection] = st.radio(
                f"{infection} - Já tratado?",
                ["Não", "Sim"],
                key=f"treated_{infection}"
            )

    if st.button("Gerar mensagem"):
        message = "Olá! Aqui estão os seus resultados:\n\n"

        for infection, result in results.items():
            if result == "Negativo":
                message += f"- {infection}: Negativo ✅\n"
                message += config[infection]["messages"]["negative"] + "\n"
            else:
                if treated_status[infection] == "Sim":
                    message += f"- {infection}: Positivo ✔️\n"
                    message += config[infection]["messages"]["positive_treated"] + "\n"
                else:
                    message += f"- {infection}: Positivo ⚠️\n"
                    message += config[infection]["messages"]["positive_not_treated"] + "\n"

        st.text_area("Mensagem final", message, height=300)

        st.button("📋 Copiar mensagem", on_click=lambda: st.session_state.update({"copied": message}))

        if "copied" in st.session_state:
            st.code(st.session_state["copied"], language="")
            st.success("Mensagem pronta para copiar! (Use Ctrl+C)")
