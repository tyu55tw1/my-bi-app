import streamlit as st
import requests
import re
from collections import Counter, defaultdict
import random
import math
import urllib3
import json
import os
import time
import base64

# 1. 基礎設定
# -------------------------------------------
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

st.set_page_config(
    page_title="彩券AI 雲端靈魂版 (v63)",
    page_icon="☁️",
    layout="centered",
    initial_sidebar_state="expanded" # 手機版預設展開側邊欄方便存檔
)

# CSS
st.markdown("""
    <style>
    .stButton>button {
        width: 100%;
        font-weight: bold;
        border-radius: 10px;
        height: 3em;
    }
    .stText {
        font-family: 'Courier New', monospace !important;
        font-weight: 600;
        font-size: 16px;
    }
    .soul-box {
        background: linear-gradient(135deg, #6dd5ed 0%, #2193b0 100%);
        padding: 15px;
        border-radius: 8px;
        color: white;
        font-weight: bold;
        margin-bottom: 15px;
        box-shadow: 0 4px 15px rgba(33, 147, 176, 0.4);
        border: 1px solid #fff;
    }
    </style>
    """, unsafe_allow_html=True)

st.title("☁️ 彩券 AI 雲端靈魂版 v63")
st.caption("靈魂代碼存檔 | 跨裝置記憶繼承 | 混合專家模型")

# 2. 記憶系統 (Memory System) - v63 雲端靈魂核心
# -------------------------------------------
BRAIN_FILE = "lottery_brain.json"

# 預設大腦
DEFAULT_BRAIN = {
    "level": 1,
    "exp": 0,
    "bingo_weights": {"h": 50, "c": 20, "r": 20, "m": 10},
    "lotto_weights": {"h": 50, "c": 20, "r": 20, "m": 10},
    "539_weights": {"h": 50, "c": 20, "r": 20, "m": 10},
    "power_weights": {"h": 50, "c": 20, "r": 20, "m": 10}
}

def get_brain():
    """ 獲取目前的大腦狀態 (優先從 Session 讀取) """
    if 'brain' not in st.session_state:
        # 嘗試從本地檔案讀取
        if os.path.exists(BRAIN_FILE):
            try:
                with open(BRAIN_FILE, "r", encoding="utf-8") as f:
                    st.session_state.brain = json.load(f)
            except:
                st.session_state.brain = DEFAULT_BRAIN.copy()
        else:
            st.session_state.brain = DEFAULT_BRAIN.copy()
    return st.session_state.brain

def save_brain_local(brain_data):
    """ 儲存到本地檔案 (電腦版用) """
    try:
        with open(BRAIN_FILE, "w", encoding="utf-8") as f:
            json.dump(brain_data, f, indent=4)
    except:
        pass

def update_brain_exp(mode, best_gene, fitness_gain):
    """ 更新大腦經驗值與參數 """
    brain = get_brain()
    
    # 1. 累積經驗
    brain["exp"] += int(fitness_gain)
    brain["level"] = 1 + (brain["exp"] // 1000)
    
    # 2. 更新參數 (加權平均學習)
    key = f"{mode}_weights"
    if key not in brain: brain[key] = DEFAULT_BRAIN["bingo_weights"].copy()
    
    old_w = brain[key]
    new_w = {}
    for k in old_w:
        # 學習率 alpha = 0.3
        new_val = (old_w[k] * 0.7) + (best_gene.get(k, old_w[k]) * 0.3)
        new_w[k] = round(new_val, 2)
    
    brain[key] = new_w
    
    # 更新 Session 與 本地檔案
    st.session_state.brain = brain
    save_brain_local(brain)
    return brain

# --- 側邊欄：靈魂管理中心 ---
with st.sidebar:
    st.header("🧬 AI 靈魂管理")
    st.info("手機用戶請在此備份/還原 AI 記憶")
    
    current_brain = get_brain()
    st.markdown(f"**目前等級: Lv.{current_brain['level']}**")
    st.markdown(f"**累積經驗: {current_brain['exp']}**")
    
    # 匯出功能
    brain_json_str = json.dumps(current_brain)
    # 簡單加密編碼 (Base64) 讓字串看起來像「代碼」且不含亂碼
    soul_code = base64.b64encode(brain_json_str.encode('utf-8')).decode('utf-8')
    
    with st.expander("📤 匯出靈魂代碼 (複製我)"):
        st.code(soul_code, language="text")
        st.caption("請複製上方代碼並存在手機記事本，下次可還原。")

    # 匯入功能
    with st.expander("📥 匯入靈魂代碼 (貼上)"):
        input_code = st.text_area("在此貼上代碼")
        if st.button("確認還原"):
            try:
                decoded_json = base64.b64decode(input_code).decode('utf-8')
                restored_brain = json.loads(decoded_json)
                st.session_state.brain = restored_brain
                save_brain_local(restored_brain)
                st.success(f"成功還原！AI 已恢復至 Lv.{restored_brain['level']}")
                time.sleep(1)
                st.rerun()
            except:
                st.error("代碼錯誤，無法還原魂魄。")

# 3. 核心演算法 (v62 邏輯)
# -------------------------------------------

def analyze_bias(pool, total_balls):
    recent_draws = pool[:400]
    if not recent_draws: return 0, 0
    odds = sum(1 for x in recent_draws if x % 2 != 0)
    bigs = sum(1 for x in recent_draws if x > total_balls/2)
    bias_odd = (odds - (len(recent_draws)-odds)) / len(recent_draws) * 100
    bias_big = (bigs - (len(recent_draws)-bigs)) / len(recent_draws) * 100
    return bias_odd, bias_big

def analyze_historical_echo(pool, last_draw, total_balls, step):
    if not last_draw or len(pool) < step * 20: return {}
    echo_scores = defaultdict(int)
    last_draw_set = set(last_draw)
    threshold = 3 if step >= 5 else 1
    if step > 10: threshold = 5
    
    for i in range(step, len(pool) - step):
        historical_draw = pool[i : i+step]
        intersection = len(last_draw_set.intersection(set(historical_draw)))
        if intersection >= threshold:
            next_draw = pool[i-step : i]
            weight = intersection * intersection
            for num in next_draw:
                if 1 <= num <= total_balls:
                    echo_scores[num] += weight
    max_score = max(echo_scores.values()) if echo_scores else 1
    return {k: (v/max_score)*30 for k, v in echo_scores.items()}

def calculate_dynamic_weight(pool, num, w_params, last_draw, mode, freq, max_f, best_tail, recent_freq, bias_odd, bias_big, echo_map):
    w_hot = w_params.get('h', 50)
    w_cold = w_params.get('c', 20)
    w_repeat = w_params.get('r', 20)
    w_mom = w_params.get('m', 10)
    
    score_h = (freq.get(num, 0) / max_f) * w_hot
    gap_ratio = 1 - (freq.get(num, 0) / max_f)
    score_c = gap_ratio * w_cold
    
    score_r = 0
    if last_draw and num in last_draw: score_r = w_repeat
    
    score_mom = 0
    score_bias = 0
    if mode == "bingo":
        score_mom = recent_freq.get(num, 0) * w_mom
        if bias_odd > 5 and num % 2 != 0: score_bias += 10
        if bias_odd < -5 and num % 2 == 0: score_bias += 10
        if bias_big > 5 and num > 40: score_bias += 10
        if bias_big < -5 and num <= 40: score_bias += 10
        
    score_echo = echo_map.get(num, 0)
    
    base = 10
    raw = base + score_h + score_c + score_r + score_mom + score_bias + score_echo
    return raw ** 2

def run_monte_carlo(weights_dict, pick_n, simulations=1000):
    population = list(weights_dict.keys())
    weights = list(weights_dict.values())
    if sum(weights) <= 0: weights = [1]*len(weights)
    results = Counter()
    for _ in range(simulations):
        draw = []
        attempts = 0
        while len(draw) < pick_n and attempts < 100:
            pick = random.choices(population, weights=weights, k=1)[0]
            if pick not in draw: draw.append(pick)
            attempts += 1
        results.update(draw)
    return results

def run_evolution_with_memory(pool, mode, total_balls):
    brain = get_brain()
    base_key = f"{mode.replace('_b', '')}_weights"
    if base_key not in brain: base_key = "bingo_weights"
    
    start_gene = brain.get(base_key, {"h": 50, "c": 20, "r": 20, "m": 10})
    
    periods = 5
    if mode == "bingo": step = 20; top_n = 10
    else: step = 7 if mode != "539" else 5; top_n = 6 if mode != "539" else 5
    if mode == "power": step = 7; top_n = 6
    if mode == "power_b": step = 7; top_n = 1
    
    required_len = (periods + 2) * step
    if len(pool) < required_len: return start_gene, 60.0, brain

    population = []
    population.append(start_gene) 
    for _ in range(9):
        mutant = {
            "h": max(0, start_gene['h'] + random.randint(-15, 15)),
            "c": max(0, start_gene['c'] + random.randint(-15, 15)),
            "r": max(0, start_gene['r'] + random.randint(-10, 10)),
            "m": max(0, start_gene['m'] + random.randint(-5, 5))
        }
        population.append(mutant)
        
    best_gene = start_gene
    scores = []
    for gene in population:
        fitness = 0
        for i in range(periods):
            start = i * step
            end = start + step
            if mode in ["lotto", "power", "power_b"]: end -= 1
            if mode == "power_b": target = [pool[start+6]]; train = pool[end:]
            else: target = pool[start:end]; train = pool[end:]
            
            freq = Counter(train)
            max_f = freq.most_common(1)[0][1] if freq else 1
            temp_scores = []
            for num in range(1, total_balls + 1):
                s = (freq.get(num,0)/max_f)*gene['h'] + (1-freq.get(num,0)/max_f)*gene['c']
                temp_scores.append((num, s))
            temp_scores.sort(key=lambda x: x[1], reverse=True)
            preds = [n for n, s in temp_scores[:top_n]]
            fitness += len(set(target).intersection(set(preds)))
        scores.append((gene, fitness))
        
    scores.sort(key=lambda x: x[1], reverse=True)
    best_gene = scores[0][0]
    fitness_gain = scores[0][1] * 10
    
    updated_brain = update_brain_exp(mode.replace("_b", ""), best_gene, fitness_gain)
    
    conf = min(99.0, 60.0 + (scores[0][1] * 5))
    return best_gene, conf, updated_brain

def eternal_predict(pool, mode, total_balls):
    periods = 10 
    if mode == "bingo": step = 20; top_n = 10
    elif mode == "539": step = 5; top_n = 5
    elif mode == "lotto": step = 7; top_n = 6
    elif mode == "power": step = 7; top_n = 6
    elif mode == "power_b": step = 7; top_n = 1
    
    best_gene, conf, brain_state = run_evolution_with_memory(pool, mode, total_balls)
    
    freq = Counter(pool)
    max_f = freq.most_common(1)[0][1] if freq else 1
    best_tail = Counter([n%10 for n in pool]).most_common(1)[0][0] if pool else 0
    last_draw = pool[:step]
    
    recent_freq = Counter()
    bias_odd, bias_big = 0, 0
    if mode == "bingo":
        bias_odd, bias_big = analyze_bias(pool, total_balls)
        recent_freq = Counter(pool[:100])

    echo_map = analyze_historical_echo(pool, last_draw, total_balls, step)

    weights_dict = {}
    for num in range(1, total_balls + 1):
        w = calculate_dynamic_weight(pool, num, best_gene, last_draw, mode, freq, max_f, best_tail, recent_freq, bias_odd, bias_big, echo_map)
        weights_dict[num] = w

    sim_results = run_monte_carlo(weights_dict, top_n, 1000)
    sorted_final = sim_results.most_common(total_balls)
    
    return sorted_final, conf, brain_state

def draw_bar_text(val1, val2, char1="🔴", char2="🔵"):
    total = val1 + val2
    if total == 0: return ""
    p1 = int((val1 / total) * 10)
    p2 = 10 - p1
    return f"{char1*p1}{char2*p2} ({val1} vs {val2})"

# 3. 爬蟲核心 (V51 穩定版)
# -------------------------------------------
@st.cache_data(ttl=60)
def fetch_data_v63(mode, limit):
    sources = []
    if mode == "bingo": sources = [("auzo", "https://lotto.auzo.tw/bingo/list.php"), ("pilio", "https://www.pilio.idv.tw/bingo/list.asp")]
    elif mode == "539": sources = [("lotto8", "https://www.lotto-8.com/listlto539.asp"), ("auzo", "https://lotto.auzo.tw/lotto539/list.php")]
    elif mode == "lotto": sources = [("lotto8", "https://www.lotto-8.com/listlto.asp"), ("pilio", "https://www.pilio.idv.tw/lotto/list.asp")]
    elif mode == "power": sources = [("lotto8", "https://www.lotto-8.com/listsuper.asp"), ("pilio", "https://www.pilio.idv.tw/super/list.asp")]

    user_agents = ["Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/114.0.0.0 Safari/537.36"]

    for src_name, url in sources:
        try:
            headers = {"User-Agent": random.choice(user_agents)}
            response = requests.get(url, headers=headers, timeout=15, verify=False)
            response.encoding = response.apparent_encoding
            clean_text = re.sub(r'[^\d]', ' ', response.text)
            tokens = clean_text.split()
            pool = []
            draw_count = 0
            
            if mode == "bingo":
                i = 0
                while i < len(tokens) - 25:
                    if len(tokens[i]) == 9 and tokens[i].startswith("11"):
                        cands = []
                        offset = 1
                        while len(cands) < 21 and i + offset < len(tokens):
                            if tokens[i+offset].isdigit():
                                v = int(tokens[i+offset])
                                if 1 <= v <= 80: cands.append(v)
                            offset += 1
                        if len(cands) >= 20:
                            pool.extend(cands[:21]) 
                            if len(cands) == 20: pool.append(0) 
                            draw_count += 1
                            i += 20 
                            if draw_count >= limit: break
                        else: i += 1
                    else: i += 1
            elif mode == "539":
                i = 0
                while i < len(tokens) - 5:
                    chunk = tokens[i:i+15]
                    cands = []
                    for t in chunk:
                        if t.isdigit():
                            v = int(t)
                            if 1 <= v <= 39 and v not in cands: cands.append(v)
                    if len(cands) >= 5:
                        pool.extend(cands[:5]); draw_count += 1; i += 5
                        if draw_count >= limit: break
                    else: i += 1
            elif mode == "lotto":
                i = 0
                while i < len(tokens) - 7:
                    chunk = tokens[i:i+20]
                    cands = []
                    for t in chunk:
                        if t.isdigit():
                            v = int(t)
                            if 1 <= v <= 49 and v not in cands: cands.append(v)
                    if len(cands) >= 7:
                        pool.extend(cands[:7]); draw_count += 1; i += 7
                        if draw_count >= limit: break
                    else: i += 1
            elif mode == "power":
                i = 0
                while i < len(tokens) - 7:
                    chunk = tokens[i:i+20]
                    cands = []
                    temp_i = 0
                    while len(cands) < 7 and temp_i < len(chunk):
                        if chunk[temp_i].isdigit():
                            v = int(chunk[temp_i])
                            if len(cands) < 6:
                                if 1 <= v <= 38 and v not in cands: cands.append(v)
                            else:
                                if 1 <= v <= 8: cands.append(v)
                        temp_i += 1
                    if len(cands) == 7:
                        pool.extend(cands); draw_count += 1; i += 7
                        if draw_count >= limit: break
                    else: i += 1
            if draw_count >= 5: return pool, src_name, draw_count
        except: continue
    return [], "Connection Error", 0

# 5. 介面
# -------------------------------------------
tab1, tab2, tab3, tab4, tab5 = st.tabs(["賓果", "超級", "539", "大樂透", "威力彩"])

# --- 賓果 ---
with tab1:
    st.subheader("☁️ 賓果 (雲端靈魂)")
    b_limit = st.radio("期數:", [50, 100], horizontal=True, key="bl")
    if st.button("🚀 讀取靈魂並分析", use_container_width=True):
        pool, src, count = fetch_data_v63("bingo", b_limit)
        if pool:
            clean_pool = []
            for i in range(0, len(pool), 21):
                clean_pool.extend(pool[i : i+20])
            
            scores, conf, brain = eternal_predict(clean_pool, "bingo", 80)
            top_10 = sorted([n for n, s in scores[:10]])
            
            exp = brain['exp']
            lv = brain['level']
            st.markdown(f"""
            <div class="soul-box">
                🧠 靈魂等級: Lv.{lv} (Exp: {exp})<br>
                🔮 靈魂信心: {conf:.1f}%<br>
                🧬 基因: H{brain['bingo_weights']['h']} / C{brain['bingo_weights']['c']}
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown("### 🏆 靈魂選號 (10碼)")
            st.code(", ".join([f"{n:02d}" for n in top_10]))
            
            st.markdown("### 🔥 靈魂共鳴")
            for i, (n, s) in enumerate(scores[:5]):
                st.text(f"第 {i+1} 名：{n:02d} 號 (共鳴 {int(s)})")
        else:
            st.error("連線失敗")

# --- 超級獎號 ---
with tab2:
    st.subheader("🔮 超級獎號")
    target = st.number_input("目標獲利 (NT$)", value=500)
    capital = st.number_input("現有本金 (NT$)", value=2000)
    if st.button("🔮 分析超級", use_container_width=True):
        pool, src, count = fetch_data_v63("bingo", 50)
        if pool:
            super_history = []
            for i in range(20, len(pool), 21):
                val = pool[i]
                if val != 0: super_history.append(val)
            if not super_history:
                st.error("無法提取超級獎號")
            else:
                rec_odd = sum(1 for n in super_history[:10] if n % 2 != 0)
                rec_big = sum(1 for n in super_history[:10] if n > 40)
                req_bet = int(target / 0.9)
                risk = int((req_bet / capital) * 100)
                advice = "✅ 安全" if risk <= 20 else "⛔ 危險"
                s1 = "🔴 追單" if rec_odd >= 6 else "🔵 追雙" if rec_odd <= 4 else "⚪ 觀望"
                s2 = "🔼 追大" if rec_big >= 6 else "🔽 追小" if rec_big <= 4 else "⚪ 觀望"
                st.success(f"建議: {s1}  |  {s2}")
                st.warning(f"建議注碼: NT$ {req_bet} (風險 {risk}% - {advice})")
                st.text(f"單雙: {draw_bar_text(rec_odd, 10-rec_odd)}")
                st.text(f"大小: {draw_bar_text(rec_big, 10-rec_big, '🔼', '🔽')}")
                st.caption(f"近10期: {super_history[:10]}")
        else:
            st.error("連線失敗")

# --- 539 ---
with tab3:
    st.subheader("🎱 539 (雲端靈魂)")
    if st.button("🎱 讀取靈魂", use_container_width=True):
        pool, src, count = fetch_data_v63("539", 30)
        if pool:
            scores, conf, brain = eternal_predict(pool, "539", 39)
            top_5 = sorted([n for n, s in scores[:5]])
            kill_nums = sorted([n for n, s in scores[-5:]])
            exp = brain['exp']
            lv = brain['level']
            st.markdown(f"""
            <div class="soul-box">
                🧠 靈魂等級: Lv.{lv} (Exp: {exp})<br>
                🔮 靈魂信心: {conf:.1f}%<br>
                🧬 基因: H{brain['539_weights']['h']} / C{brain['539_weights']['c']}
            </div>
            """, unsafe_allow_html=True)
            st.markdown("### 🏆 靈魂選號 (5碼)")
            st.code(", ".join([f"{n:02d}" for n in top_5]))
            st.markdown("### 📊 靈魂共鳴")
            for i, (n, s) in enumerate(scores[:5]):
                st.text(f"第 {i+1} 名：{n:02d} 號 (共鳴 {int(s)})")
            st.error(f"❌ 記憶排除: {', '.join([f'{n:02d}' for n in kill_nums])}")
        else:
            st.error("連線失敗")

# --- 大樂透 ---
with tab4:
    st.subheader("🔵 大樂透 (雲端靈魂)")
    if st.button("🔵 讀取靈魂", use_container_width=True):
        pool, src, count = fetch_data_v63("lotto", 30)
        if pool:
            draws = [pool[i:i+7] for i in range(0, len(pool), 7)]
            normal = []; special = []
            for d in draws: normal.extend(d[:6]); special.append(d[6])
            scores, conf, brain = eternal_predict(normal, "lotto", 49)
            top_scores = sorted([n for n, s in scores[:6]])
            sp = Counter(special).most_common(1)[0][0] if special else 1
            exp = brain['exp']
            lv = brain['level']
            st.markdown(f"""
            <div class="soul-box">
                🧠 靈魂等級: Lv.{lv} (Exp: {exp})<br>
                🔮 靈魂信心: {conf:.1f}%
            </div>
            """, unsafe_allow_html=True)
            st.markdown("### 🏆 靈魂選號 (6碼)")
            st.code(", ".join([f"{n:02d}" for n in top_scores]))
            st.markdown(f"### 🌟 特別號: **{sp:02d}**")
            st.markdown("### 📊 靈魂共鳴")
            for i, (n, s) in enumerate(scores[:6]):
                st.text(f"第 {i+1} 名：{n:02d} 號 (共鳴 {int(s)})")
        else:
            st.error("連線失敗")

# --- 威力彩 ---
with tab5:
    st.subheader("🟢 威力彩 (雲端靈魂)")
    if st.button("🟢 讀取靈魂", use_container_width=True):
        pool, src, count = fetch_data_v63("power", 30)
        if pool:
            draws = [pool[i:i+7] for i in range(0, len(pool), 7)]
            pool_a = []; pool_b = []
            for d in draws: pool_a.extend(d[:6]); pool_b.append(d[6])
            scores_a, conf_a, brain = eternal_predict(pool_a, "power", 38)
            top_a = sorted([n for n, s in scores_a[:6]])
            cnt_b = Counter(pool_b)
            last_b = pool_b[0] if pool_b else 0
            w_b = {i: (cnt_b.get(i,0)*10 + (50 if i==last_b else 0) + 5)**2 for i in range(1,9)}
            sim_b = run_monte_carlo(w_b, 1, 1000)
            top_b = sim_b.most_common(1)[0][0]
            exp = brain['exp']
            lv = brain['level']
            st.markdown(f"""
            <div class="soul-box">
                🧠 靈魂等級: Lv.{lv} (Exp: {exp})<br>
                🔮 A區信心: {conf_a:.1f}%
            </div>
            """, unsafe_allow_html=True)
            st.markdown("### 🏆 A區 6 碼")
            st.code(", ".join([f"{n:02d}" for n in top_a]))
            st.markdown(f"### 🎯 B區定膽: **0{top_b}**")
            st.markdown("### 📊 A區靈魂共鳴")
            for i, (n, s) in enumerate(scores_a[:6]):
                st.text(f"第 {i+1} 名：{n:02d} 號 (共鳴 {int(s)})")
        else:
            st.error("連線失敗")