import streamlit as st
import google.generativeai as genai
import os
import time
import asyncio
from PIL import Image
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# ==========================================
# [보안] 깃허브에 올릴 때는 키를 지우고 st.secrets를 사용하세요!
# 로컬 테스트용으로는 일단 입력하셔도 됩니다.
GOOGLE_API_KEY = st.secrets["GOOGLE_API_KEY"]
TELEGRAM_TOKEN = st.secrets["TELEGRAM_TOKEN"]
# ==========================================

genai.configure(api_key=GOOGLE_API_KEY)
model = genai.GenerativeModel('gemini-2.5-pro')

st.set_page_config(page_title="KEC 통합 감리 시스템", page_icon="⚡")

# 1. KEC 문서 로드 (웹/텔레그램 공용)
@st.cache_resource
def load_kec_doc():
    file_path = "KEC.pdf"
    if os.path.exists(file_path):
        doc = genai.upload_file(path=file_path)
        while doc.state.name == 'PROCESSING':
            time.sleep(2)
            doc = genai.get_file(doc.name)
        return doc
    return None

kec_document = load_kec_doc()

# --- 텔레그램 봇 로직 ---
async def handle_telegram_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("텔레그램 사진 수신. KEC 분석 중...")
    photo_file = await update.message.photo[-1].get_file()
    temp_path = "tg_photo.jpg"
    await photo_file.download_to_drive(temp_path)
    
    img_file = genai.upload_file(path=temp_path)
    prompt = "제공된 KEC 문서를 바탕으로 이 사진의 전기 설비 위반 사항을 분석해줘."
    
    response = model.generate_content([img_file, prompt, kec_document] if kec_document else [img_file, prompt])
    await update.message.reply_text(response.text)
    os.remove(temp_path)

# 텔레그램 봇을 별도 스레드에서 실행하는 함수
def run_tg_bot():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    app = Application.builder().token(TELEGRAM_TOKEN).build()
    app.add_handler(MessageHandler(filters.PHOTO, handle_telegram_photo))
    app.run_polling()

# --- 웹 화면 (Streamlit) 로직 ---
st.title("⚡ KEC 통합 감리 AI (웹 & 텔레그램)")

if st.button("🤖 텔레그램 봇 가동 시작"):
    import threading
    threading.Thread(target=run_tg_bot, daemon=True).start()
    st.success("텔레그램 봇이 백그라운드에서 가동 중입니다!")

# (이하 기존 웹 업로드 로직 동일...)
uploaded_file = st.file_uploader("현장 사진 업로드", type=["jpg", "png"])
if uploaded_file:
    # ... 분석 로직 ...
    st.write("웹에서도 분석이 가능합니다.")