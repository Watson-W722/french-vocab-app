import streamlit as st
import pandas as pd
import random
import time
import re

# ==========================================
# 1. 設定與 CSS 樣式 (Design System)
# ==========================================
st.set_page_config(page_title="法語助手 - Design Edition", page_icon="🇫🇷", layout="wide")

# 定義色票 (配合您的圖片)
COLORS = {
    "dark_teal": "#264653",
    "teal": "#2a9d8f",
    "yellow": "#e9c46a",
    "orange": "#FF8000",      # ★ 更新：修正為您指定的鮮豔橘色
    "red": "#e76f51",
    "bg_light": "#f8f9fa"
}

# 注入自定義 CSS
st.markdown(f"""
<style>
    /* 全域字體與背景 */
    .stApp {{
        background-color: {COLORS['bg_light']};
        color: {COLORS['dark_teal']};
    }}
    
    /* 側邊欄背景 */
    section[data-testid="stSidebar"] {{
        background-color: {COLORS['dark_teal']};
    }}
    
    /* 側邊欄 H1-H3 標題 */
    section[data-testid="stSidebar"] h1, section[data-testid="stSidebar"] h2, section[data-testid="stSidebar"] h3 {{
        color: {COLORS['yellow']} !important;
    }}
    
    /* 側邊欄一般文字 (預設白色) */
    section[data-testid="stSidebar"] p, section[data-testid="stSidebar"] label {{
        color: white !important;
        font-size: 1.1rem !important;
    }}
    
    /* ★★★ 修正 1：側邊欄 Expander (收合選單) 標題顏色 ★★★ */
    /* 強制將「模式選擇」與「測驗設定」標題改為橘色 */
    section[data-testid="stSidebar"] .streamlit-expanderHeader p,
    section[data-testid="stSidebar"] .streamlit-expanderHeader span {{
        color: {COLORS['orange']} !important;
        font-weight: bold !important;
    }}
    /* 修正 Expander 的箭頭圖示也為橘色 */
    section[data-testid="stSidebar"] .streamlit-expanderHeader svg {{
        fill: {COLORS['orange']} !important;
    }}

    /* ★★★ 修正 2：側邊欄 下拉選單(Selectbox) 與 輸入框(Input) ★★★ */
    /* 設定未展開時的顯示文字為橘色，背景白色 */
    section[data-testid="stSidebar"] div[data-baseweb="select"] > div,
    section[data-testid="stSidebar"] input {{
        background-color: white !important;
        color: {COLORS['orange']} !important;
        border: 2px solid {COLORS['orange']} !important; /* 加個橘色邊框讓它更明顯 */
        border-radius: 12px;
    }}
    
    /* 設定下拉選單的箭頭顏色 */
    section[data-testid="stSidebar"] div[data-baseweb="select"] svg {{
        fill: {COLORS['orange']} !important;
    }}

    /* ★★★ 修正 3：下拉選單展開後的選項文字 (Popover) ★★★ */
    /* 這是關鍵：讓選單拉下來後的選項文字也是橘色 (或深色以免白底白字) */
    div[data-baseweb="popover"] li div, 
    div[data-baseweb="popover"] div {{
        color: {COLORS['orange']} !important; 
        font-weight: bold;
    }}
    
    /* 主畫面輸入框圓角化 (不影響側邊欄的設定) */
    .stMain .stTextInput input, .stMain .stSelectbox div[data-baseweb="select"] > div {{
        border-radius: 12px;
        border: 2px solid #e2e8f0;
        padding: 10px;
    }}
    .stMain .stTextInput input:focus {{
        border-color: {COLORS['teal']};
        box-shadow: 0 0 0 1px {COLORS['teal']};
    }}
    
    /* 按鈕樣式 (Primary - Teal) */
    div.stButton > button {{
        width: 100%;
        border-radius: 12px;
        font-weight: bold;
        border: 2px solid {COLORS['dark_teal']};
        color: {COLORS['dark_teal']};
        transition: all 0.3s;
    }}
    div.stButton > button:hover {{
        border-color: {COLORS['red']};
        color: {COLORS['red']};
    }}
    
    /* Expander (卡片) 優化 - 這是主畫面的設定 */
    .stMain .streamlit-expanderHeader {{
        background-color: white;
        border-radius: 10px;
        border: 1px solid #eee;
        font-size: 1.1rem;
        font-weight: 600;
        color: {COLORS['dark_teal']};
    }}
    
    /* 進度條顏色 */
    .stProgress > div > div > div > div {{
        background-image: linear-gradient(to right, {COLORS['teal']}, {COLORS['yellow']});
    }}
    
</style>
""", unsafe_allow_html=True)

# ==========================================
# 2. 資料處理與 Google Sheets 連線
# ==========================================

# 模擬資料 (若還沒連上 Google Sheets 先用這個測試)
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

# 正式連線函式 (使用快取避免延遲)
@st.cache_data(ttl=600)  # TTL=600秒 (10分鐘) 自動刷新，防止連線過於頻繁
def load_data(use_mock=True):
    if use_mock:
        return get_mock_data()
    
    # --- Google Sheets 連線設定區 ---
    # 實際部署時，請在 .streamlit/secrets.toml 設定您的 GCP 憑證或公開連結
    # 這裡示範使用 st-gsheets-connection (需在 requirements.txt 加入 st-gsheets-connection)
    try:
        from streamlit_gsheets import GSheetsConnection
        conn = st.connection("gsheets", type=GSheetsConnection)
        # 讀取 Google Sheet (預設讀取第一張工作表)
        # 記得要在 secrets.toml 中設定 [connections.gsheets] spreadsheet = "您的試算表網址"
        df = conn.read()
        return df
    except Exception as e:
        st.error(f"連線 Google Sheets 失敗，切換回測試資料。錯誤: {e}")
        return get_mock_data()

# ------------------------------------
# 設定：是否使用假資料 (測試完成後改成 False)
USE_MOCK_DATA = False 
# ------------------------------------

df = load_data(USE_MOCK_DATA)

# ==========================================
# 3. Session State 初始化
# ==========================================
if 'quiz_state' not in st.session_state:
    st.session_state.quiz_state = {
        'active': False,          # 是否正在測驗中
        'questions': [],          # 題目列表
        'current_index': 0,       # 目前第幾題
        'score': 0,               # 得分
        'wrong_answers': [],      # 錯題列表 (儲存 row dict)
        'submitted': False,       # 當前題目是否已送出答案
        'user_answer': "",        # 使用者輸入
        'feedback': None,         # 回饋訊息 (True/False, CorrectAnswer)
        'quiz_type': ""           # 測驗類型
    }

# ==========================================
# 4. 輔助函式 (Logic)
# ==========================================

def start_quiz(dataset, q_type, num_questions=20):
    # 隨機選題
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
    """將單字隨機挖空 (保留首尾，中間挖空 50%)"""
    if len(word) <= 2: return "_" * len(word)
    chars = list(word)
    num_to_mask = max(1, int(len(word) * 0.5))
    # 排除首尾索引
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
    
    # 簡單的標準化比對 (可選擇是否嚴格比對重音)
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
    # 使用錯題列表重新開始
    mistakes = st.session_state.quiz_state['wrong_answers']
    q_type = st.session_state.quiz_state['quiz_type']
    
    if not mistakes:
        return

    # 將 list of dict 轉回 DataFrame 以便使用 sample (雖然這邊不需要 sample)
    # 這裡直接重置 state 即可
    st.session_state.quiz_state = {
        'active': True,
        'questions': mistakes, # 直接用錯題當題庫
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
    st.markdown(f"<p style='color:{COLORS['teal']}; font-size:0.9rem;'>Design Edition 2024</p>", unsafe_allow_html=True)
    
    # 模式選擇
    with st.expander("📌 模式選擇 (Mode)", expanded=True):
        mode = st.radio(
            "請選擇功能",
            ["📖 單字卡列表", "📝 測驗挑戰"],
            label_visibility="collapsed"
        )
    
    # 資料狀態
    st.markdown("---")
    st.subheader("📊 題庫狀態")
    total_words = len(df)
    st.markdown(f"<h3 style='color:white; margin:0;'>{total_words} <span style='font-size:0.8rem'>words</span></h3>", unsafe_allow_html=True)
    
    # 如果是測驗模式，顯示測驗設定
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
    
    # 搜尋列
    search_term = st.text_input("🔍 搜尋單字或定義...", "").lower()
    
    # 篩選資料
    if search_term:
        filtered_df = df[
            df['WORD_FRENCH'].str.lower().str.contains(search_term) | 
            df['DEFINITION_CH'].str.contains(search_term)
        ]
    else:
        filtered_df = df

    st.markdown(f"<p style='color:gray'>顯示 {len(filtered_df)} 筆資料</p>", unsafe_allow_html=True)

    # 卡片顯示
    for index, row in filtered_df.iterrows():
        # 自定義 Header 顯示格式
        pos_color = COLORS['teal'] if 'n' in row['POS'] else COLORS['orange'] # 名詞青色，其他橘色
        header_text = f"{row['WORD_FRENCH']}  |  {row['POS']}  |  {row['DEFINITION_CH']}"
        
        with st.expander(header_text):
            # 內容區塊
            st.markdown(f"**例句：**")
            # 這裡簡單處理 highlight，實際可更複雜
            example_html = f"""
            <div style="background-color: #fffcf2; padding: 15px; border-left: 5px solid {COLORS['yellow']}; border-radius: 5px;">
                <p style="font-size: 1.1rem; color: {COLORS['dark_teal']}; font-style: italic; margin:0;">
                    {row['EXAMPLE_FULL']}
                </p>
            </div>
            """
            st.markdown(example_html, unsafe_allow_html=True)

# --- 畫面 B: 測驗模式 ---
elif mode == "📝 測驗挑戰":
    state = st.session_state.quiz_state
    
    # 如果還沒按開始，顯示歡迎畫面
    if not state['active']:
        st.markdown("""
        <div style="text-align: center; padding: 50px;">
            <h1 style="color: #264653;">準備好了嗎？</h1>
            <p style="font-size: 1.2rem;">請從左側側邊欄點擊 <b>「🚀 開始測驗」</b></p>
        </div>
        """, unsafe_allow_html=True)
    
    # 如果測驗結束 (Index 超出範圍)
    elif state['current_index'] >= len(state['questions']):
        # 結算畫面
        score = state['score']
        total = len(state['questions'])
        percentage = int((score / total) * 100)
        
        st.title("🎉 測驗完成！")
        
        # 成績看板
        st.markdown(f"""
        <div style="background: linear-gradient(135deg, {COLORS['teal']}, {COLORS['dark_teal']}); 
                    padding: 30px; border-radius: 20px; color: white; text-align: center; margin-bottom: 30px;">
            <h3 style="color:white; opacity:0.8;">最終得分</h3>
            <h1 style="font-size: 4rem; margin: 10px 0; color: {COLORS['yellow']}">{score} <span style="font-size: 2rem; color:white;">/ {total}</span></h1>
            <div style="background: rgba(255,255,255,0.2); display: inline-block; padding: 5px 15px; border-radius: 20px;">
                正確率: {percentage}%
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # 錯題練習按鈕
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

        # 答題列表回顧
        st.subheader("📝 答題回顧")
        for q in state['questions']:
            # 判斷這題是否在錯題列表中 (利用 WORD_FRENCH 作為 ID 比較簡單，雖不嚴謹)
            is_wrong = any(w['WORD_FRENCH'] == q['WORD_FRENCH'] for w in state['wrong_answers'])
            
            if is_wrong:
                st.error(f"❌ {q['WORD_FRENCH']} ({q['DEFINITION_CH']})")
            else:
                st.success(f"✅ {q['WORD_FRENCH']} ({q['DEFINITION_CH']})")

    # 測驗進行中
    else:
        current_q = state['questions'][state['current_index']]
        q_type_str = state['quiz_type']
        
        # 進度條
        progress = (state['current_index'] + 1) / len(state['questions'])
        st.progress(progress)
        
        col_info1, col_info2 = st.columns([1,1])
        col_info1.markdown(f"**第 {state['current_index'] + 1} / {len(state['questions'])} 題**")
        col_info2.markdown(f"<div style='text-align:right; color:{COLORS['teal']}; font-weight:bold;'>Score: {state['score']}</div>", unsafe_allow_html=True)

        # 顯示題目卡片
        st.markdown(f"""
        <div style="background-color: white; border: 2px solid #eee; border-radius: 20px; padding: 40px; text-align: center; margin: 20px 0; box-shadow: 0 4px 6px rgba(0,0,0,0.05);">
            <p style="color: {COLORS['orange']}; font-weight: bold; letter-spacing: 2px; font-size: 0.9rem;">QUESTION</p>
            <h2 style="color: {COLORS['dark_teal']}; font-size: 2.5rem; margin-top: 10px;">
                {
                    current_q['DEFINITION_CH'] if "單字拚寫" in q_type_str else 
                    mask_word(current_q['WORD_FRENCH']) if "單字填空" in q_type_str else 
                    current_q['EXAMPLE_BLANKED']
                }
            </h2>
            <p style="color: gray; margin-top: 10px;">
                {current_q['POS'] if "單字拚寫" in q_type_str else current_q['DEFINITION_CH']}
            </p>
        </div>
        """, unsafe_allow_html=True)

        # 作答區 (利用 Form 避免 Enter 直接送出導致刷新問題)
        placeholder = st.empty()
        
        # 如果還沒送出答案
        if not state['submitted']:
            with placeholder.form(key=f"q_form_{state['current_index']}"):
                user_val = st.text_input("您的答案 (請輸入法文):", key="input_answer")
                submit_btn = st.form_submit_button("送出答案")
                
                if submit_btn:
                    state['user_answer'] = user_val
                    check_answer()
                    st.rerun()
        
        # 如果已送出答案 -> 顯示回饋與下一題按鈕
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