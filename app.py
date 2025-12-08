import streamlit as st
import pandas as pd
import random
import time
import re

# ==========================================
# 1. 設定與 CSS 樣式 (Design System)
# ==========================================
st.set_page_config(page_title="法語助手 - Blue Edition", page_icon="🇫🇷", layout="wide")

# 更新：使用您上傳圖片中的藍色系色票，並加入橘色
COLORS = {
    "dark_blue": "#123F68",   # Color 01 (側邊欄背景、主要文字)
    "blue": "#0D5897",        # Color 02 (主要按鈕)
    "light_blue": "#1C8DDB",  # Color 03 (次要強調)
    "pale_blue": "#85C5F4",   # Color 04 (裝飾、邊框)
    "bg_light": "#E2EFFC",    # Color 05 (網頁背景)
    "white": "#FFFFFF",
    "red": "#E76F51",         # 錯誤提示色
    "orange": "#FF8000"       # ★ 新增：您指定的橘色
}

# 注入自定義 CSS
st.markdown(f"""
<style>
    /* 全域字體與背景 */
    .stApp {{
        background-color: {COLORS['bg_light']};
        color: {COLORS['dark_blue']};
    }}
    
    /* --- 側邊欄 (Sidebar) 樣式 --- */
    section[data-testid="stSidebar"] {{
        background-color: {COLORS['dark_blue']};
    }}
    
    /* 側邊欄標題顏色 (H1-H3) - 使用淺藍色點綴 */
    section[data-testid="stSidebar"] h1, section[data-testid="stSidebar"] h2 {{
        color: {COLORS['pale_blue']} !important;
    }}
    
    /* 側邊欄一般文字 (說明文字) - 設為白色以利閱讀 */
    section[data-testid="stSidebar"] p, section[data-testid="stSidebar"] label, section[data-testid="stSidebar"] span {{
        color: {COLORS['white']};
        font-size: 1.05rem;
    }}

    /* ★★★ 關鍵修正 1：側邊欄內的 Expander (收合選單) 標題顏色 ★★★ */
    /* 強制將「模式選擇」與「測驗設定」這些標題改為橘色 (#FF8000) */
    /* 使用更精確的選擇器來覆蓋預設樣式 */
    section[data-testid="stSidebar"] .streamlit-expanderHeader p, 
    section[data-testid="stSidebar"] .streamlit-expanderHeader span,
    section[data-testid="stSidebar"] .streamlit-expanderHeader {{
        color: {COLORS['orange']} !important; 
        font-weight: bold !important;
        font-size: 1.1rem !important;
    }}
    
    /* 修正 Expander 的箭頭圖示顏色也為橘色 */
    section[data-testid="stSidebar"] .streamlit-expanderHeader svg {{
        fill: {COLORS['orange']} !important;
    }}
    
    /* 確保 Expander 展開後的背景不會讓橘色字看不清楚 (保持白色背景) */
    section[data-testid="stSidebar"] .streamlit-expanderContent {{
        background-color: transparent !important;
        color: {COLORS['white']} !important;
    }}

    /* ★★★ 關鍵修正 2：下拉選單 (Selectbox) 與 輸入框 (Input) ★★★ */
    /* 1. 未點擊時的顯示框：白底深藍字 */
    section[data-testid="stSidebar"] div[data-baseweb="select"] > div,
    section[data-testid="stSidebar"] input {{
        background-color: {COLORS['white']} !important;
        color: {COLORS['dark_blue']} !important;
        border-radius: 12px;
        border: 2px solid {COLORS['pale_blue']};
    }}
    
    /* 2. 下拉後的選單列表 (Popover) - 這是關鍵，必須針對 data-baseweb="popover" 設定 */
    /* 確保下拉後的選項是深色字，不然會變成白字配白底 */
    div[data-baseweb="popover"] li, 
    div[data-baseweb="popover"] div {{
        color: {COLORS['dark_blue']} !important;
    }}
    
    /* 修正下拉選單的箭頭圖示顏色 */
    section[data-testid="stSidebar"] div[data-baseweb="select"] svg {{
        fill: {COLORS['dark_blue']} !important;
    }}
    
    /* --- 按鈕樣式 (Primary - Blue) --- */
    div.stButton > button {{
        width: 100%;
        border-radius: 12px;
        font-weight: bold;
        border: 2px solid {COLORS['dark_blue']};
        color: {COLORS['dark_blue']};
        background-color: {COLORS['white']};
        transition: all 0.3s;
    }}
    div.stButton > button:hover {{
        background-color: {COLORS['blue']};
        border-color: {COLORS['blue']};
        color: {COLORS['white']};
    }}
    
    /* --- 主畫面單字卡 (Expander) 優化 --- */
    /* 這是影響右側主畫面的，保持深藍字 */
    .stMain .streamlit-expanderHeader {{
        background-color: {COLORS['white']};
        border-radius: 10px;
        border: 1px solid {COLORS['pale_blue']};
        color: {COLORS['dark_blue']} !important;
    }}
    
    /* --- 進度條顏色 --- */
    .stProgress > div > div > div > div {{
        background-image: linear-gradient(to right, {COLORS['light_blue']}, {COLORS['blue']});
    }}
    
</style>
""", unsafe_allow_html=True)

# ==========================================
# 2. 資料處理與 Google Sheets 連線
# ==========================================

# 模擬資料
def get_mock_data():
    data = {
        "WORD_FRENCH": ["Bonjour", "Manger", "Voiture", "Chat", "Pomme", "Maison", "Livre", "Rouge", "Petit", "Grand"],
        "POS": ["n.m.", "v.", "n.f.", "n.m.", "n.f.", "n.f.", "n.m.", "adj.", "adj.", "adj."],
        "DEFINITION_CH": ["早安/你好", "吃", "汽車", "貓", "蘋果", "房子", "書", "紅色的", "小的", "大的"],
        "EXAMPLE_FULL": [
            "Bonjour, comment allez-vous?", "Je vais manger une pomme.", "J'ai une voiture rouge.", 
            "Le chat est noir.", "C'est une pomme.", "Ma maison est grande.", "Je lis un livre.", 
            "La voiture est rouge.", "Il est petit.", "C'est un grand arbre."
        ],
        "EXAMPLE_BLANKED": [
            "______, comment allez-vous?", "Je vais ______ une pomme.", "J'ai une ______ rouge.",
            "Le ______ est noir.", "C'est une ______.", "Ma ______ est grande.", "Je lis un ______.",
            "La voiture est ______.", "Il est ______.", "C'est un ______ arbre."
        ]
    }
    return pd.DataFrame(data)

# 正式連線函式
@st.cache_data(ttl=600)
def load_data(use_mock=True):
    if use_mock:
        return get_mock_data()
    
    try:
        from streamlit_gsheets import GSheetsConnection
        conn = st.connection("gsheets", type=GSheetsConnection)
        df = conn.read()
        return df
    except Exception as e:
        st.error(f"連線 Google Sheets 失敗，切換回測試資料。錯誤: {e}")
        return get_mock_data()

# ------------------------------------
# 設定：是否使用假資料 (正式上線請改為 False)
USE_MOCK_DATA = False 
# ------------------------------------

df = load_data(USE_MOCK_DATA)

# ==========================================
# 3. Session State 初始化
# ==========================================
if 'quiz_state' not in st.session_state:
    st.session_state.quiz_state = {
        'active': False,
        'questions': [],
        'current_index': 0,
        'score': 0,
        'wrong_answers': [],
        'submitted': False,
        'user_answer': "",
        'feedback': None,
        'quiz_type': ""
    }

# ==========================================
# 4. 輔助函式 (Logic)
# ==========================================

def start_quiz(dataset, q_type, num_questions=20):
    sample_size = min(len(dataset), num_questions)
    questions = dataset.sample(n=sample_size).to_dict('records')
    
    st.session_state.quiz_state = {
        'active': True,
        'questions': questions,
        'current_index': 0,
        'score': 0,
        'wrong_answers': [],
        'submitted': False,
        'user_answer': "",
        'feedback': None,
        'quiz_type': q_type
    }

def mask_word(word):
    if len(word) <= 2: return "_" * len(word)
    chars = list(word)
    num_to_mask = max(1, int(len(word) * 0.5))
    indices = list(range(1, len(word) - 1))
    mask_indices = random.sample(indices, min(len(indices), num_to_mask))
    
    masked_str = ""
    for i, char in enumerate(word):
        if i in mask_indices:
            masked_str += "_"
        else:
            masked_str += char
    return masked_str

def check_answer():
    state = st.session_state.quiz_state
    current_q = state['questions'][state['current_index']]
    user_input = state['user_answer'].strip()
    correct_answer = current_q['WORD_FRENCH']
    
    is_correct = user_input.lower() == correct_answer.lower()
    
    if is_correct:
        state['score'] += 1
        state['feedback'] = (True, correct_answer)
    else:
        state['wrong_answers'].append(current_q)
        state['feedback'] = (False, correct_answer)
    
    state['submitted'] = True

def next_question():
    state = st.session_state.quiz_state
    state['current_index'] += 1
    state['submitted'] = False
    state['user_answer'] = ""
    state['feedback'] = None

def restart_quiz_with_mistakes():
    mistakes = st.session_state.quiz_state['wrong_answers']
    q_type = st.session_state.quiz_state['quiz_type']
    
    if not mistakes:
        return

    st.session_state.quiz_state = {
        'active': True,
        'questions': mistakes,
        'current_index': 0,
        'score': 0,
        'wrong_answers': [],
        'submitted': False,
        'user_answer': "",
        'feedback': None,
        'quiz_type': q_type
    }

# ==========================================
# 5. 側邊欄設計
# ==========================================
with st.sidebar:
    st.title("🇫🇷 法語助手")
    # 修正錯誤：使用 COLORS['orange'] 而不是 COLORS['#FF8000']
    st.markdown(f"<p style='color:{COLORS['orange']}; font-size:0.9rem;'>Blue Edition 2024</p>", unsafe_allow_html=True)
    
    # 這裡的標題會被 CSS 強制轉為橘色
    with st.expander("📌 模式選擇 (Mode)", expanded=True):
        mode = st.radio(
            "請選擇功能",
            ["📖 單字卡列表", "📝 測驗挑戰"],
            label_visibility="collapsed"
        )
    
    st.markdown("---")
    st.subheader("📊 題庫狀態")
    total_words = len(df)
    st.markdown(f"<h3 style='color:{COLORS['orange']}; margin:0;'>{total_words} <span style='font-size:0.8rem; opacity:0.8; color:{COLORS['white']}'>words</span></h3>", unsafe_allow_html=True)
    
    if mode == "📝 測驗挑戰":
        with st.expander("⚙️ 測驗設定", expanded=True):
            quiz_type = st.selectbox(
                "測驗類型",
                ["(1) 單字拚寫 (看中文寫法文)", "(2) 單字填空 (挖空練習)", "(3) 例句填空"]
            )
            num_q = st.selectbox("每組題數", [10, 20, 30], index=1)
            
            if st.button("🚀 開始測驗", type="primary"):
                start_quiz(df, quiz_type, num_q)

# ==========================================
# 6. 主畫面邏輯
# ==========================================

# --- 畫面 A: 單字列表 ---
if mode == "📖 單字卡列表":
    st.title("📖 單字列表清單")
    
    search_term = st.text_input("🔍 搜尋單字或定義...", "").lower()
    
    if search_term:
        filtered_df = df[
            df['WORD_FRENCH'].str.lower().str.contains(search_term) | 
            df['DEFINITION_CH'].str.contains(search_term)
        ]
    else:
        filtered_df = df

    st.markdown(f"<p style='color:{COLORS['dark_blue']}; opacity:0.7'>顯示 {len(filtered_df)} 筆資料</p>", unsafe_allow_html=True)

    for index, row in filtered_df.iterrows():
        if 'n' in row['POS']:
            pos_color = COLORS['dark_blue']
            bg_badge = COLORS['pale_blue']
        elif 'v' in row['POS']:
            pos_color = COLORS['blue']
            bg_badge = "#E3F2FD" 
        else:
            pos_color = "#555"
            bg_badge = "#F5F5F5"

        header_text = f"{row['WORD_FRENCH']}  |  {row['POS']}  |  {row['DEFINITION_CH']}"
        
        with st.expander(header_text):
            st.markdown(f"**例句：**")
            example_html = f"""
            <div style="background-color: {COLORS['white']}; padding: 15px; border-left: 5px solid {COLORS['light_blue']}; border-radius: 5px; box-shadow: 0 2px 5px rgba(0,0,0,0.05);">
                <p style="font-size: 1.1rem; color: {COLORS['dark_blue']}; font-style: italic; margin:0;">
                    {row['EXAMPLE_FULL']}
                </p>
            </div>
            """
            st.markdown(example_html, unsafe_allow_html=True)

# --- 畫面 B: 測驗模式 ---
elif mode == "📝 測驗挑戰":
    state = st.session_state.quiz_state
    
    if not state['active']:
        st.markdown(f"""
        <div style="text-align: center; padding: 50px;">
            <h1 style="color: {COLORS['dark_blue']};">準備好了嗎？</h1>
            <p style="font-size: 1.2rem; color: {COLORS['blue']};">請從左側側邊欄點擊 <b>「🚀 開始測驗」</b></p>
        </div>
        """, unsafe_allow_html=True)
    
    elif state['current_index'] >= len(state['questions']):
        score = state['score']
        total = len(state['questions'])
        percentage = int((score / total) * 100)
        
        st.title("🎉 測驗完成！")
        
        st.markdown(f"""
        <div style="background: linear-gradient(135deg, {COLORS['blue']}, {COLORS['dark_blue']}); 
                    padding: 30px; border-radius: 20px; color: white; text-align: center; margin-bottom: 30px; box-shadow: 0 10px 20px rgba(18, 63, 104, 0.2);">
            <h3 style="color:{COLORS['pale_blue']}; opacity:0.9;">最終得分</h3>
            <h1 style="font-size: 4rem; margin: 10px 0; color: white">{score} <span style="font-size: 2rem; color:{COLORS['pale_blue']};">/ {total}</span></h1>
            <div style="background: rgba(255,255,255,0.2); display: inline-block; padding: 5px 15px; border-radius: 20px;">
                正確率: {percentage}%
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        col1, col2 = st.columns(2)
        if state['wrong_answers']:
            if col1.button("🔄 練習錯題 (Review Mistakes)"):
                restart_quiz_with_mistakes()
                st.rerun()
        else:
            col1.success("太強了！全對！ 🎉")
            
        if col2.button("🏠 回到首頁"):
            state['active'] = False
            st.rerun()

        st.subheader("📝 答題回顧")
        for q in state['questions']:
            is_wrong = any(w['WORD_FRENCH'] == q['WORD_FRENCH'] for w in state['wrong_answers'])
            if is_wrong:
                st.error(f"❌ {q['WORD_FRENCH']} ({q['DEFINITION_CH']})")
            else:
                st.success(f"✅ {q['WORD_FRENCH']} ({q['DEFINITION_CH']})")

    else:
        current_q = state['questions'][state['current_index']]
        q_type_str = state['quiz_type']
        
        progress = (state['current_index'] + 1) / len(state['questions'])
        st.progress(progress)
        
        col_info1, col_info2 = st.columns([1,1])
        col_info1.markdown(f"**第 {state['current_index'] + 1} / {len(state['questions'])} 題**")
        col_info2.markdown(f"<div style='text-align:right; color:{COLORS['blue']}; font-weight:bold;'>Score: {state['score']}</div>", unsafe_allow_html=True)

        st.markdown(f"""
        <div style="background-color: {COLORS['white']}; border: 2px solid {COLORS['pale_blue']}; border-radius: 20px; padding: 40px; text-align: center; margin: 20px 0; box-shadow: 0 4px 15px rgba(0,0,0,0.05);">
            <p style="color: {COLORS['light_blue']}; font-weight: bold; letter-spacing: 2px; font-size: 0.9rem;">QUESTION</p>
            <h2 style="color: {COLORS['dark_blue']}; font-size: 2.5rem; margin-top: 10px;">
                {
                    current_q['DEFINITION_CH'] if "單字拚寫" in q_type_str else 
                    mask_word(current_q['WORD_FRENCH']) if "單字填空" in q_type_str else 
                    current_q['EXAMPLE_BLANKED']
                }
            </h2>
            <p style="color: #666; margin-top: 10px;">
                {current_q['POS'] if "單字拚寫" in q_type_str else current_q['DEFINITION_CH']}
            </p>
        </div>
        """, unsafe_allow_html=True)

        placeholder = st.empty()
        
        if not state['submitted']:
            with placeholder.form(key=f"q_form_{state['current_index']}"):
                user_val = st.text_input("您的答案 (請輸入法文):", key="input_answer")
                submit_btn = st.form_submit_button("送出答案")
                
                if submit_btn:
                    state['user_answer'] = user_val
                    check_answer()
                    st.rerun()
        
        else:
            is_correct, correct_ans = state['feedback']
            if is_correct:
                st.success("🎉 Correct! 答對了！")
            else:
                st.error(f"❌ Wrong! 正確答案是： {correct_ans}")
                st.markdown(f"您輸入的是： {state['user_answer']}")
            
            if st.button("下一題 ➡️", type="primary"):
                next_question()
                st.rerun()