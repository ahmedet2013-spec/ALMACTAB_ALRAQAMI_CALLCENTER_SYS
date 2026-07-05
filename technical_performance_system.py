import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime, timedelta
import os
import time
import io
from sqlalchemy import create_engine, text # تأكد من وجود هذا السطر

# --- مكان وضع الرابط ---
DB_URL = st.secrets["DB_URL"]
def get_engine():
    return create_engine(DB_URL)

# نقوم بإنشاء المحرك مرة واحدة فقط
engine = get_engine()

if not os.path.exists("uploads/contracts"): os.makedirs("uploads/contracts")
if not os.path.exists("uploads/reports"): os.makedirs("uploads/reports")

st.set_page_config(page_title="منظومة الأداء الفني - المكتب الرقمي", layout="wide")
st.markdown("""<style>
    @import url('https://fonts.googleapis.com/css2?family=Tajawal:wght@400;700&display=swap');
    body, [data-testid="stSidebar"], .stApp { font-family: 'Tajawal', sans-serif; direction: RTL; text-align: right; }
    th { background-color: #1E3A8A !important; color: white !important; }
    .developer-card { background-color: #f8fafc; padding: 15px; border-radius: 8px; border-right: 4px solid #1E3A8A; margin-top: 20px; }
</style>""", unsafe_allow_html=True)

if 'logged_in' not in st.session_state: st.session_state['logged_in'] = False
if not st.session_state['logged_in']:
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        if os.path.exists("MAC logo resized.png"): st.image("MAC logo resized.png", use_container_width=True)
        with st.form("login"):
            user_input = st.text_input("اسم المستخدم")
            pass_input = st.text_input("كلمة المرور", type="password")
            if st.form_submit_button("دخول"): # تم إضافة زر الدخول هنا
                if user_input == "Ahmed" and pass_input == "admin123":
                    st.session_state['logged_in'] = True; st.rerun()
                else: st.error("خطأ في البيانات")
    st.stop()
def calculate_sla_status(exp_date_str):
    if not exp_date_str: return "غير محدد"
    try:
        exp_date = datetime.strptime(exp_date_str, "%Y-%m-%d").date()
        delta = (exp_date - datetime.now().date()).days
        return f"🟢 ساري ({delta} يوم)" if delta > 0 else "🔴 منتهي"
    except: return "خطأ"

menu = st.sidebar.radio("القائمة:", ["📊 لوحة التحكم", "🔍 البحث", "➕ بلاغ جديد", "🖥️ إدارة البلاغات", "📅 الزيارات", "🏢 العملاء", "👨‍💻 الفنيين", "⚙️ العقود"])
if st.sidebar.button("تسجيل الخروج"): st.session_state['logged_in'] = False; st.rerun()
if menu == "📊 لوحة التحكم":
    st.title("📊 الملخص الشهري")
    df = pd.read_sql_query(text("SELECT t.*, c.name as client_name FROM tickets t JOIN equipment e ON t.equipment_id=e.id JOIN clients c ON e.client_id=c.id"), engine)
    st.dataframe(df, use_container_width=True)

elif menu == "🔍 البحث":
    sn = st.text_input("السيريال (S/N):")
    if sn:
        df = pd.read_sql_query(text("SELECT * FROM equipment WHERE serial_number=:sn"), engine, params={"sn": sn})
        st.write(df)

elif menu == "➕ بلاغ جديد":
    with st.form("add_ticket"):
        equip_df = pd.read_sql_query(text("SELECT e.id, c.name||' - '||e.model as label FROM equipment e JOIN clients c ON e.client_id=c.id"), engine)
        sel = st.selectbox("الجهاز:", equip_df['label'])
        eq_id = equip_df.loc[equip_df['label'] == sel, 'id'].values[0]
        issue = st.text_area("وصف العطل:")
        if st.form_submit_button("حفظ"):
            with engine.begin() as conn:
                conn.execute(text("INSERT INTO tickets (equipment_id, issue_description, status) VALUES (:eid, :desc, 'مفتوح')"), {"eid": int(eq_id), "desc": issue})
            st.success("تم الحفظ!")

elif menu == "🖥️ إدارة البلاغات":
    df = pd.read_sql_query(text("SELECT * FROM tickets ORDER BY id DESC"), engine)
    st.dataframe(df, use_container_width=True)
    t_id = st.number_input("رقم البلاغ:", min_value=1)
    if st.button("إغلاق"):
        with engine.begin() as conn:
            conn.execute(text("UPDATE tickets SET status='مغلق' WHERE id=:id"), {"id": t_id})
        st.rerun()
elif menu == "📅 الزيارات":
    df = pd.read_sql_query(text("SELECT * FROM pm_visits"), engine)
    st.dataframe(df, use_container_width=True)

elif menu == "🏢 العملاء":
    df = pd.read_sql_query(text("SELECT * FROM clients"), engine)
    st.dataframe(df, use_container_width=True)

elif menu == "👨‍💻 الفنيين":
    df = pd.read_sql_query(text("SELECT * FROM technicians"), engine)
    st.dataframe(df, use_container_width=True)

elif menu == "⚙️ العقود":
    df = pd.read_sql_query(text("SELECT * FROM sla_types"), engine)
    st.dataframe(df, use_container_width=True)
    new_sla = st.text_input("عقد جديد:")
    if st.button("إضافة"):
        with engine.begin() as conn:
            conn.execute(text("INSERT INTO sla_types (name) VALUES (:name)"), {"name": new_sla})
        st.rerun()