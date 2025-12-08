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
    "orange": "#FF8000",      # ★ 鮮豔橘色 (側邊欄標題/輸入框文字)
    "red": "#e76f51",         # ★ 紅色 (重置按鈕/錯誤提示)
    "bg_light": "#f8f9fa"
}

# 定義測驗類型常數 (確保 Key 值一致)
QUIZ_TYPES = [
    "(1) 單字拚寫 (看中文寫法文)", 
    "(2) 單字填空 (挖空練習)", 
    "(3) 例句填空"
]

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
    
    /* ★★★ 修正側邊欄下拉選單 (Selectbox) 文字看不見的問題 ★★★ */
    /* 強制設定側邊欄內的下拉選單文字為深色 */
    section[data-testid="stSidebar"] div[data-baseweb="select"] span {{
        color: {COLORS['dark_teal']} !important;
    }}
    section[data-testid="stSidebar"] div[data-baseweb="select"] div {{
        color: {COLORS['dark_teal']} !important;
    }}
    /* 下拉選單展開後的選項顏色 */
    div[data-baseweb="popover"] li div {{
        color: {COLORS['dark_teal']} !important;
    }}
    /* 下拉選單箭頭顏色 */
    section[data-testid="stSidebar"] div[data-baseweb="select"] svg {{
        fill: {COLORS['dark_teal']} !important;
    }}

    /* 主畫面輸入框圓角化 */
    .stMain .stTextInput input, .stMain .stSelectbox div[data-baseweb="select"] > div {{
        border-radius: 12px;
        border: 2px solid #e2e8f0;
        padding: 10px;
    }}
    .stMain .stTextInput input:focus {{
        border-color: {COLORS['teal']};
        box-shadow: 0 0 0 1px {COLORS['teal']};
    }}
    
    /* --- 按鈕樣式 (全域) --- */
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

    /* ★★★ 關鍵修正：側邊欄「重置按鈕」樣式 (紅色外框) ★★★ */
    section[data-testid="stSidebar"] .stButton:last-of-type button {{
        border-color: {COLORS['red']} !important;
        color: {COLORS['red']} !important;
        background-color: transparent !important;
    }}
    section[data-testid="stSidebar"] .stButton:last-of-type button:hover {{
        background-color: {COLORS['red']} !important;
        color: white !important;
    }}

    /* ★★★ 加強修正：Radio Button 選項卡片化 (分開顯示) ★★★ */
    section[data-testid="stSidebar"] .stRadio label {{
        margin-bottom: 15px !important;        
        padding: 15px !important;              
        background-color: rgba(255, 255, 255, 0.08) !important; 
        border-radius: 10px !important;        
        border: 1px solid transparent;         
        transition: all 0.2s;
    }}
    
    /* 滑鼠懸停效果 */
    section[data-testid="stSidebar"] .stRadio label:hover {{
        background-color: rgba(255, 255, 255, 0.15) !important; 
        border: 1px solid {COLORS['teal']} !important;          
        cursor: pointer;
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
    try:
        from streamlit_gsheets import GSheetsConnection
        conn = st.connection("gsheets", type=GSheetsConnection)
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

# 初始化題庫池 (修正：改為 Dictionary，針對不同題型獨立記錄)
if 'quiz_pools' not in st.session_state:
    # 針對每一種題型，都預設放入所有資料的索引
    initial_indices = list(range(len(df)))
    st.session_state.quiz_pools = {
        q_type: list(initial_indices) for q_type in QUIZ_TYPES
    }

# ==========================================
# 4. 輔助函式 (Logic)
# ==========================================

def start_quiz(dataset, q_type, num_questions=20):
    # --- 邏輯修正：使用獨立的循環題庫池 (Independent Pool Sampling) ---
    
    # 1. 確保 quiz_pools 結構完整
    if 'quiz_pools' not in st.session_state:
        st.session_state.quiz_pools = {}
    
    # 如果這個題型還沒有池子 (可能是新加的)，初始化它
    if q_type not in st.session_state.quiz_pools:
        st.session_state.quiz_pools[q_type] = list(range(len(dataset)))
        
    # 取得該題型目前的池子
    current_pool = st.session_state.quiz_pools[q_type]
    
    # 過濾掉可能已經不存在的 index (防呆，避免資料來源變動導致 error)
    valid_indices = set(range(len(dataset)))
    current_pool = [i for i in current_pool if i in valid_indices]
    
    chosen_indices = []
    
    # 2. 開始選題
    # 如果池子裡的題目夠多，直接選
    if len(current_pool) >= num_questions:
        selected = random.sample(current_pool, num_questions)
        chosen_indices.extend(selected)
        # 從池子中移除已選的
        for x in selected:
            current_pool.remove(x)
            
    # 如果池子題目不夠 (例如剩 5 題，但要考 20 題)
    else:
        # A. 先把池子裡剩下的全拿出來
        chosen_indices.extend(current_pool)
        needed = num_questions - len(current_pool)
        
        # B. 重置該題型的池子 (補滿所有題目)
        full_pool = list(range(len(dataset)))
        
        # C. 從滿的池子中再選出不夠的數量 (needed)
        # 為了避免剛剛選過的題目立刻又出現，我們盡量從「未選過」的題目中挑
        candidates = [i for i in full_pool if i not in chosen_indices]
        
        if len(candidates) >= needed:
            selected_new = random.sample(candidates, needed)
        else:
            # 如果題目總數真的太少 (比 num_questions 還少)，那就只能重複了
            selected_new = random.sample(full_pool, needed)
            
        chosen_indices.extend(selected_new)
        
        # D. 更新池子：新的池子應該是「滿的」減去「這次補選的」
        current_pool = [i for i in full_pool if i not in selected_new]

    # 3. 更新狀態 (寫回該題型的池子)
    st.session_state.quiz_pools[q_type] = current_pool
    
    # 4. 根據選出的 index 抓取資料
    questions = dataset.iloc[chosen_indices].to_dict('records')
    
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
    """將單字隨機挖空"""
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
    st.markdown(f"<p style='color:{COLORS['teal']}; font-size:0.9rem;'>Design Edition 2025</p>", unsafe_allow_html=True)
    
    # 1. 模式選擇
    st.markdown(f"<p style='color:{COLORS['orange']}; font-weight:bold; font-size:1.1rem; margin-top:20px; margin-bottom:10px;'>📌 模式選擇 (Mode)</p>", unsafe_allow_html=True)
    mode = st.radio(
        "請選擇功能",
        ["📖 單字卡列表", "📝 測驗挑戰"],
        label_visibility="collapsed"
    )
    
    # 2. 測驗設定 (調整順序：先選類型，下面才能正確顯示該類型的題庫狀態)
    quiz_type_selected = QUIZ_TYPES[0] # 預設值
    
    if mode == "📝 測驗挑戰":
        #st.markdown("---")
        st.markdown(f"<p style='color:{COLORS['orange']}; font-weight:bold; font-size:1.1rem; margin-top:10px; margin-bottom:10px;'>⚙️ 測驗設定</p>", unsafe_allow_html=True)
        
        # 讓使用者選擇類型
        quiz_type_selected = st.selectbox(
            "測驗類型",
            QUIZ_TYPES
        )
        num_q = st.selectbox("每組題數", [10, 20, 30], index=1)
        
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("🚀 開始測驗", type="primary"):
            start_quiz(df, quiz_type_selected, num_q)

    # 3. 資料狀態 (現在移到下方，可以根據上面選的類型顯示正確剩餘數)
    #st.markdown("---")
    st.subheader("📊 題庫狀態")
    total_words = len(df)
    
    # 根據目前模式顯示不同資訊
    if mode == "📝 測驗挑戰":
        # 顯示該類型的剩餘題數
        # 確保 key 存在
        if 'quiz_pools' not in st.session_state:
             st.session_state.quiz_pools = {qt: list(range(len(df))) for qt in QUIZ_TYPES}
        
        current_pool_list = st.session_state.quiz_pools.get(quiz_type_selected, [])
        remaining_words = len(current_pool_list)
        
        # ★ 修正處：將 COLORS['pale_blue'] 改為 COLORS['yellow']
        st.markdown(f"""
        <div style='color:white;'>
            <h3 style='margin:0;'>{total_words} <span style='font-size:0.8rem'>words</span></h3>
            <p style='font-size:0.85rem; opacity:0.9; margin-top:10px; line-height:1.4;'>
                目前選擇: <br><span style='color:{COLORS['yellow']};'>{quiz_type_selected[:8]}...</span>
            </p>
            <p style='font-size:0.9rem; margin-top:5px;'>
                本輪剩餘未考: <span style='color:{COLORS['yellow']}; font-weight:bold; font-size:1.2rem;'>{remaining_words}</span> 題
            </p>
        </div>
        """, unsafe_allow_html=True)
    else:
        # 單字卡模式，只顯示總數
        st.markdown(f"<h3 style='color:white; margin:0;'>{total_words} <span style='font-size:0.8rem'>words</span></h3>", unsafe_allow_html=True)


    # 4. 測試用重置按鈕
    st.markdown("---")
    if st.button("🗑️ 重置系統狀態 (Reset)"):
        st.session_state.clear()
        st.rerun()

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

    st.markdown(f"<p style='color:gray'>顯示 {len(filtered_df)} 筆資料</p>", unsafe_allow_html=True)

    for index, row in filtered_df.iterrows():
        pos_color = COLORS['teal'] if 'n' in row['POS'] else COLORS['orange']
        header_text = f"{row['WORD_FRENCH']}  |  {row['POS']}  |  {row['DEFINITION_CH']}"
        
        with st.expander(header_text):
            st.markdown(f"**例句：**")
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
    
    if not state['active']:
        st.markdown("""
        <div style="text-align: center; padding: 50px;">
            <h1 style="color: #264653;">準備好了嗎？</h1>
            <p style="font-size: 1.2rem;">請從左側側邊欄點擊 <b>「🚀 開始測驗」</b></p>
        </div>
        """, unsafe_allow_html=True)
    
    elif state['current_index'] >= len(state['questions']):
        score = state['score']
        total = len(state['questions'])
        percentage = int((score / total) * 100)
        
        st.title("🎉 測驗完成！")
        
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
        col_info2.markdown(f"<div style='text-align:right; color:{COLORS['teal']}; font-weight:bold;'>Score: {state['score']}</div>", unsafe_allow_html=True)

        st.markdown(f"""
        <div style="background-color: white; border: 2px solid #eee; border-radius: 20px; padding: 40px; text-align: center; margin: 20px 0; box-shadow: 0 4px 6px rgba(0,0,0,0.05);">
            <p style="color: {COLORS['orange']}; font-weight: bold; letter-spacing: 2px; font-size: 0.9rem;">QUESTION</p>
            <h2 style="color: {COLORS['dark_teal']}; font-size: 2.5rem; margin-top: 10px;">
                {
                    current_q['DEFINITION_CH'] if "單字拚寫" in q_type_str else 
                    mask_word(current_q['WORD_FRENCH']) if "單字填空" in q_type_str else 
                    current_q['EXAMPLE_BLANKED'].replace("[BLANK]", "______")
                }
            </h2>
            <p style="color: gray; margin-top: 10px;">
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