import json
from pathlib import Path

import streamlit as st
import recommendation_engine


BASE_DIR = Path(__file__).parent


def load_questions():
    file_path = BASE_DIR / "questions.json"

    try:
        with file_path.open("r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        st.error("questions.json dosyasi bulunamadi.")
        st.stop()
    except json.JSONDecodeError as error:
        st.error(
            "questions.json dosyasinda format hatasi var. "
            f"Satir: {error.lineno}, Sutun: {error.colno}"
        )
        st.stop()


st.set_page_config(
    page_title="Pompa Secim Asistani",
    page_icon="⚙️",
    layout="wide"
)

questions = load_questions()

st.title("Pompa Secim Asistani")
st.caption(
    "Musteri cevaplarini teknik pompa secim kriterlerine "
    "donusturen uzman sistem"
)

st.info(
    "Teknik degerleri bilmenize gerek yoktur. "
    "Uygulamanizi ve urununuzu tarif etmeniz yeterlidir."
)

st.divider()

left_column, right_column = st.columns(2)

with left_column:
    product = st.selectbox(
        "1. Hangi urun tasinacak?",
        questions["products"]
    )

    consistency = st.selectbox(
        "2. Urunun akiskanligi nasil?",
        questions["consistency"]
    )

    sensitivity = st.selectbox(
        "3. Urun zarar gormeye veya kopurmeye hassas mi?",
        questions["sensitivity"]
    )

    solids = st.selectbox(
        "4. Urunun icinde parca veya tane var mi?",
        questions["solids"]
    )

    destination = st.selectbox(
        "5. Urun nereye tasinacak?",
        questions["destination"]
    )

    line_type = st.selectbox(
        "6. Transfer hatti nasil?",
        questions["line_type"]
    )

    cip_same_pump = st.selectbox(
        "7. Ayni pompa temizlik sivisini da tasiyacak mi?",
        questions["cip_same_pump"]
    )

with right_column:
    application = st.selectbox(
        "8. Uygulamanin temel amaci nedir?",
        questions["application"]
    )

    capacity = st.selectbox(
        "9. Bir saatte yaklasik ne kadar urun tasinacak?",
        questions["capacity"]
    )

    sector = st.selectbox(
        "10. Uygulama hangi sektorde?",
        questions["sector"]
    )

    suction_condition = st.selectbox(
        "11. Pompa urunu nasil alacak?",
        questions["suction_condition"],
        help=(
            "Pompanin dolu tank altinda mi calisacagini, "
            "yoksa urunu yukari dogru emmesi gerekip "
            "gerekmedigini belirtin."
        )
    )

    flow_variation = st.selectbox(
        "12. Proses sirasinda debi nasil degisecek?",
        questions["flow_variation"]
    )

    dry_run_risk = st.selectbox(
        "13. Tank bosaldiginda pompa calismaya devam edebilir mi?",
        questions["dry_run_risk"]
    )

    backflow_risk = st.selectbox(
        "14. Pompa durdugunda urun geri akabilir mi?",
        questions["backflow_risk"]
    )

st.divider()

if st.button(
    "Pompa Ailesini Oner",
    type="primary",
    use_container_width=True
):
    answers = {
        "product": product,
        "consistency": consistency,
        "sensitivity": sensitivity,
        "solids": solids,
        "destination": destination,
        "line_type": line_type,
        "cip_same_pump": cip_same_pump,
        "application": application,
        "capacity": capacity,
        "sector": sector,
        "suction_condition": suction_condition,
        "flow_variation": flow_variation,
        "dry_run_risk": dry_run_risk,
        "backflow_risk": backflow_risk
    }

    try:
        results = recommendation_engine.calculate_recommendations(answers)

        if len(results) < 2:
            st.error("En az iki pompa ailesi sonucu bulunmasi gerekiyor.")
            st.stop()

        best_result = results[0]
        alternative_result = results[1]

        safety_warnings = (
            recommendation_engine.generate_safety_warnings(
                answers=answers,
                best_pump_key=best_result["key"]
            )
        )

    except FileNotFoundError as error:
        st.error(f"Gerekli JSON dosyasi bulunamadi: {error.filename}")
        st.stop()
    except json.JSONDecodeError as error:
        st.error(
            "JSON dosyalarindan birinde format hatasi var. "
            f"Satir: {error.lineno}, Sutun: {error.colno}"
        )
        st.stop()
    except KeyError as error:
        st.error(f"JSON dosyasinda eksik alan var: {error}")
        st.stop()

    st.success(
        f"Onerilen Pompa Ailesi: {best_result['name']}"
    )

    metric_column_1, metric_column_2, metric_column_3 = st.columns(3)

    with metric_column_1:
        st.metric(
            "Uygunluk",
            f"%{best_result['suitability']}"
        )

    with metric_column_2:
        st.metric(
            "Know-How Puani",
            best_result["score"]
        )

    with metric_column_3:
        st.metric(
            "Alternatif",
            alternative_result["name"]
        )

    st.subheader("Pompa Ailesi")
    st.write(best_result["description"])

    st.write("Ornek urun aileleri:")

    for pump_example in best_result["examples"]:
        st.write(f"- {pump_example}")

    st.subheader("Guclu Yonleri")

    for strength in best_result["strengths"]:
        st.write(f"- {strength}")

    with st.expander("Bu pompa neden onerildi?"):
        if best_result["explanations"]:
            for explanation in best_result["explanations"]:
                st.write(f"- {explanation}")
        else:
            st.write("Yeterli eslesen kural bulunamadi.")

    st.subheader("Alternatif Pompa")

    st.write(
        f"{alternative_result['name']} - "
        f"Uygunluk: %{alternative_result['suitability']}"
    )

    st.warning(
        "Bu sonuc pompa ailesi on secimidir. "
        "Kesin model secimi icin debi, sistem direnci, sicaklik, "
        "viskozite, NPSH, boru capi ve pompa egrileri teknik ekip "
        "tarafindan kontrol edilmelidir."
    )

    st.subheader("Proje ve Emniyet Uyarilari")

    if safety_warnings:
        for warning in safety_warnings:
            st.warning(warning)
    else:
        st.info("Bu cevaplar icin ek bir emniyet uyarisi olusmadi.")