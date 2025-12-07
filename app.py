import streamlit as st
import pandas as pd
import random
# import io

# ==========================================
# 1. 初始化設定與資料準備
# ==========================================
st.set_page_config(page_title="法文單字特訓 B1", page_icon="🇫🇷", layout="centered")

# 👇 請將這裡換成您剛剛從 Google Sheet "發布到網路" 取得的 CSV 連結
# 注意：連結結尾通常會是 output=csv
SHEET_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vRFpzDCLgsCywmm_3384RrsGKFwMW9ihBJdB3bgWX7wSgO5vOCfo_IL-6Yz1zJWH5zkTlItgUyPM0xD/pub?gid=0&single=true&output=csv"

# ttl=600 表示資料會快取 600 秒 (10分鐘)。
# 超過時間後，若有人重新整理頁面，Streamlit 就會去 Google Sheet 抓最新資料。
@st.cache_data(ttl=600)
def load_data():
    try:
        # 直接從網址讀取 CSV
        df = pd.read_csv(SHEET_URL)
        
        # 簡單的資料驗證：確保必要欄位存在
        required_columns = ['WORD_FRENCH', 'DEFINITION_CH', 'EXAMPLE_BLANKED', 'BLANK_WORD']
        if not all(col in df.columns for col in required_columns):
            st.error("Google Sheet 格式錯誤！請確認欄位名稱是否正確 (WORD_FRENCH, DEFINITION_CH, etc.)")
            return pd.DataFrame() # 回傳空表避免程式崩潰
            
        return df
    except Exception as e:
        st.error(f"無法讀取 Google Sheet 資料，請檢查連結是否正確。\n錯誤訊息: {e}")
        return pd.DataFrame()

df = load_data()

# 如果讀取失敗或資料表是空的，停止執行後續程式
if df.empty:
    st.stop()

# ==========================================
# 2. Session State 管理 (狀態保存)
# ==========================================
if 'missed_words' not in st.session_state:
    st.session_state['missed_words'] = [] # 儲存錯題的完整 row 資料

if 'quiz_state' not in st.session_state:
    st.session_state['quiz_state'] = {
        'active': False,
        'mode': None,
        'data': [],
        'current_index': 0,
        'score': 0,
        'answers_history': [], # 紀錄每題對錯
        'show_feedback': False, # 是否顯示答案階段
        'last_user_input': ""
    }

# ==========================================
# 3. 輔助函式
# ==========================================
def reset_quiz(mode, dataset):
    """初始化測驗"""
    # 如果題目少於 20 題，就取全部，否則取 20 題
    sample_size = min(20, len(dataset))
    if sample_size == 0:
        st.error("沒有足夠的單字可以進行測驗！")
        return

    # 隨機抽樣
    quiz_data = dataset.sample(n=sample_size).reset_index(drop=True)
    
    st.session_state['quiz_state'] = {
        'active': True,
        'mode': mode,
        'data': quiz_data,
        'current_index': 0,
        'score': 0,
        'answers_history': [],
        'show_feedback': False,
        'last_user_input': ""
    }

def mask_word(word):
    """隨機挖空單字中的字母 (保留首尾字母，中間隨機挖空)"""
    if len(word) <= 2:
        return "_" * len(word)
    
    word_list = list(word)
    # 隨機選擇要遮蔽的索引 (不含首尾)
    num_to_mask = max(1, int(len(word) * 0.5)) # 遮蔽約 50%
    indices = random.sample(range(1, len(word)-1), num_to_mask)
    
    for i in indices:
        word_list[i] = "_"
    
    return "".join(word_list)

def check_answer():
    """核對答案邏輯"""
    state = st.session_state['quiz_state']
    current_row = state['data'].iloc[state['current_index']]
    
    # 取得標準答案 (去除空白、轉小寫)
    if state['mode'] == 'sentence':
        correct_ans = str(current_row['BLANK_WORD']).strip().lower()
    else:
        correct_ans = str(current_row['WORD_FRENCH']).strip().lower()
        
    user_ans = state['last_user_input'].strip().lower()
    
    is_correct = (user_ans == correct_ans)
    
    # 更新分數與歷史
    if is_correct:
        state['score'] += 1
        state['answers_history'].append({'word': current_row['WORD_FRENCH'], 'result': 'Correct'})
        # 如果是錯題複習模式，答對了就從錯題本移除 (需要比對 WORD_FRENCH)
        if state['mode'] == 'missed_review':
            st.session_state['missed_words'] = [
                w for w in st.session_state['missed_words'] 
                if w['WORD_FRENCH'] != current_row['WORD_FRENCH']
            ]
    else:
        state['answers_history'].append({'word': current_row['WORD_FRENCH'], 'result': 'Wrong'})
        # 如果不是錯題複習模式，答錯要加入錯題本 (避免重複加入)
        if state['mode'] != 'missed_review':
            existing_words = [w['WORD_FRENCH'] for w in st.session_state['missed_words']]
            if current_row['WORD_FRENCH'] not in existing_words:
                st.session_state['missed_words'].append(current_row.to_dict())

    state['show_feedback'] = True

def next_question():
    """進入下一題"""
    state = st.session_state['quiz_state']
    state['current_index'] += 1
    state['show_feedback'] = False
    state['last_user_input'] = ""

# ==========================================
# 4. 介面佈局
# ==========================================

# --- 側邊欄 ---
with st.sidebar:
    st.header("功能選單")
    app_mode = st.radio("選擇模式", ["📖 單字列表", "📝 開始測驗", "📕 錯題本"])
    
    st.divider()
    st.metric("錯題本數量", len(st.session_state['missed_words']))
    if st.button("清除所有錯題"):
        st.session_state['missed_words'] = []
        st.rerun()

# --- 主頁面邏輯 ---

if app_mode == "📖 單字列表":
    st.title("📖 法文單字總表")
    st.dataframe(df[['WORD_FRENCH', 'POS', 'DEFINITION_CH', 'EXAMPLE_FULL']], use_container_width=True)

elif app_mode == "📕 錯題本":
    st.title("📕 我的錯題本")
    if len(st.session_state['missed_words']) == 0:
        st.info("目前沒有錯題，太棒了！")
    else:
        missed_df = pd.DataFrame(st.session_state['missed_words'])
        st.dataframe(missed_df[['WORD_FRENCH', 'DEFINITION_CH', 'EXAMPLE_FULL']], use_container_width=True)

elif app_mode == "📝 開始測驗":
    state = st.session_state['quiz_state']
    
    # --- 如果測驗未開始，顯示設定畫面 ---
    if not state['active']:
        st.title("📝 選擇測驗模式")
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🔤 (1-1) 單字拼寫 (看中文拼法文)", use_container_width=True):
                reset_quiz('spelling', df)
                st.rerun()
            
            if st.button("🧩 (2) 單字填空 (補全單字)", use_container_width=True):
                reset_quiz('partial', df)
                st.rerun()

        with col2:
            if st.button("✍️ (3) 例句填空 (依上下文填詞)", use_container_width=True):
                reset_quiz('sentence', df)
                st.rerun()
                
            if st.button("🔄 (1-2) 錯題練習 (複習錯字)", use_container_width=True):
                if len(st.session_state['missed_words']) == 0:
                    st.warning("錯題本是空的！先去練習別的模式吧。")
                else:
                    missed_df = pd.DataFrame(st.session_state['missed_words'])
                    reset_quiz('missed_review', missed_df)
                    st.rerun()

    # --- 測驗進行中 ---
    elif state['current_index'] < len(state['data']):
        current_row = state['data'].iloc[state['current_index']]
        total_q = len(state['data'])
        
        # 標題區
        st.title(f"問題 {state['current_index'] + 1} / {total_q}")
        st.progress((state['current_index']) / total_q)
        st.caption(f"目前得分: {state['score']}")

        # 顯示題目 (根據模式不同)
        st.markdown("### 請回答：")
        
        question_text = ""
        hint_text = ""
        
        if state['mode'] in ['spelling', 'missed_review']:
            # 模式 1: 給中文，拼法文
            st.info(f"中文解釋： **{current_row['DEFINITION_CH']}**")
            st.text(f"詞性：{current_row['POS']}")
            
        elif state['mode'] == 'partial':
            # 模式 2: 單字挖空
            masked = mask_word(current_row['WORD_FRENCH'])
            st.header(f"🔤 {masked}")
            st.text(f"中文解釋：{current_row['DEFINITION_CH']}")
            
        elif state['mode'] == 'sentence':
            # 模式 3: 例句填空
            st.info(f"例句： **{current_row['EXAMPLE_BLANKED']}**")
            st.text(f"中文解釋：{current_row['DEFINITION_CH']}")

        # 作答區與回饋區
        if not state['show_feedback']:
            # 輸入框 (綁定 key 以便清空)
            user_input = st.text_input("請輸入法文單字/詞彙", key="input_box")
            
            if st.button("送出答案", type="primary"):
                state['last_user_input'] = user_input # 保存輸入
                check_answer() # 核對
                st.rerun() # 重整顯示回饋
        else:
            # 顯示回饋
            st.text_input("您的答案", value=state['last_user_input'], disabled=True)
            
            correct_word = current_row['BLANK_WORD'] if state['mode'] == 'sentence' else current_row['WORD_FRENCH']
            
            # 判斷剛才的結果 (看歷史記錄最後一筆)
            last_result = state['answers_history'][-1]['result']
            
            if last_result == 'Correct':
                st.success(f"✅ 答對了！正確答案是：{correct_word}")
            else:
                st.error(f"❌ 答錯了！正確答案是：{correct_word}")
                
            # 顯示完整例句作為補充學習
            st.markdown(f"**完整例句：** {current_row['EXAMPLE_FULL']}")
            
            if st.button("下一題 ➡️", type="primary"):
                next_question()
                st.rerun()

    # --- 測驗結束結算畫面 ---
    else:
        st.balloons()
        st.title("🎉 測驗結束！")
        final_score = state['score']
        total = len(state['data'])
        
        st.metric(label="最終得分", value=f"{final_score} / {total}", delta=f"{int(final_score/total*100)}%")
        
        st.subheader("本次答題檢討")
        
        # 整理結算表
        results = []
        for i, row in state['data'].iterrows():
            res = state['answers_history'][i]['result']
            icon = "✅" if res == 'Correct' else "❌"
            results.append({
                "單字": row['WORD_FRENCH'],
                "中文": row['DEFINITION_CH'],
                "結果": icon
            })
        st.table(pd.DataFrame(results))
        
        if st.button("回到主選單"):
            state['active'] = False
            st.rerun()