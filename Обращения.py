import os
from hmac import compare_digest

import streamlit as st

from event_log import export_csv, get_report

st.title("Обращения для администратора")
admin_password = os.environ.get("NIKA_ADMIN_PASSWORD")
if not admin_password:
    st.warning("Пароль администратора ещё не задан. Настройте его перед запуском Ники.")
    st.stop()

if not st.session_state.get("admin_signed_in"):
    with st.form("admin_login", clear_on_submit=True):
        password = st.text_input("Пароль администратора", type="password")
        submitted = st.form_submit_button("Войти")
    if submitted:
        if compare_digest(password.encode("utf-8"), admin_password.encode("utf-8")):
            st.session_state["admin_signed_in"] = True
            st.rerun()
        st.error("Неверный пароль.")
    st.stop()

if st.button("Выйти"):
    st.session_state.pop("admin_signed_in", None)
    st.rerun()

st.caption("Учебная очередь. В таблице отображаются время, категория и номер обращения.")

queue = get_report()["queue"]
if queue:
    st.write(f"Всего направлено человеку — {len(queue)}")
    st.dataframe(
        [
            {
                "Время (UTC)": case["timestamp"],
                "Категория": case["category"],
                "Номер обращения": case.get("case_id") or "Без номера",
            }
            for case in reversed(queue)
        ],
        hide_index=True,
    )
else:
    st.info("Пока нет обращений, направленных человеку.")

st.download_button("Скачать журнал CSV", export_csv(), "events.csv", mime="text/csv")
