import streamlit as st
import random
from copy import deepcopy

st.set_page_config(page_title="2026 世界杯抽签（修正版）", layout="wide")

# ---------------------------
# 球队与洲际（中文）
# ---------------------------
TEAM_CONTINENT = {
    # POT1 (12)
    "加拿大": "CONCACAF", "墨西哥": "CONCACAF", "美国": "CONCACAF",
    "西班牙": "UEFA", "阿根廷": "CONMEBOL", "法国": "UEFA",
    "英格兰": "UEFA", "巴西": "CONMEBOL", "葡萄牙": "UEFA",
    "荷兰": "UEFA", "比利时": "UEFA", "德国": "UEFA",

    # POT2 (12)
    "克罗地亚": "UEFA", "摩洛哥": "CAF", "哥伦比亚": "CONMEBOL",
    "乌拉圭": "CONMEBOL", "瑞士": "UEFA", "日本": "AFC",
    "塞内加尔": "CAF", "伊朗": "AFC", "韩国": "AFC",
    "厄瓜多尔": "CONMEBOL", "奥地利": "UEFA", "澳大利亚": "AFC",

    # POT3 (12)
    "挪威": "UEFA", "巴拿马": "CONCACAF", "埃及": "CAF",
    "阿尔及利亚": "CAF", "苏格兰": "UEFA", "巴拉圭": "CONMEBOL",
    "突尼斯": "CAF", "科特迪瓦": "CAF", "乌兹别克斯坦": "AFC",
    "卡塔尔": "AFC", "沙特": "AFC", "南非": "CAF",

    # POT4 (12)
    "约旦": "AFC", "佛得角": "CAF", "加纳": "CAF",
    "库拉索": "CONCACAF", "海地": "CONCACAF", "新西兰": "OFC",
    "欧预赛A胜者": "UEFA", "欧预赛B胜者": "UEFA", "欧预赛C胜者": "UEFA",
    "欧预赛D胜者": "UEFA",
    "FIFA附加赛1": "CONCACAF", "FIFA附加赛2": "CAF",
}

# 构造 POTS（按上面顺序切片）
keys = list(TEAM_CONTINENT.keys())
POTS = {
    "POT1": keys[0:12],
    "POT2": keys[12:24],
    "POT3": keys[24:36],
    "POT4": keys[36:48],
}

GROUPS = [chr(ord('A') + i) for i in range(12)]  # A-L


# ---------------------------
# Session State
# ---------------------------
if "groups" not in st.session_state:
    st.session_state.groups = {g: [] for g in GROUPS}

if "pots" not in st.session_state:
    st.session_state.pots = {p: random.sample(teams, len(teams)) for p, teams in POTS.items()}

if "pot_index" not in st.session_state:
    st.session_state.pot_index = 0


# ---------------------------
# 洲际限制规则
# ---------------------------
def continent_ok_for_group_with_state(groups_state, group_name, team):
    cont = TEAM_CONTINENT[team]
    existing = [TEAM_CONTINENT[t] for t in groups_state[group_name]]
    if cont == "UEFA":
        return existing.count("UEFA") < 2
    else:
        return cont not in existing


# ---------------------------
# 回溯完整匹配
# ---------------------------
def assign_pot_via_backtrack(pot_list, groups_state, max_attempts=300):

    n = len(pot_list)
    assert n == len(GROUPS)

    def try_once(seed=None):
        gs = {g: list(v) for g, v in groups_state.items()}
        teams = pot_list[:]

        if seed is not None:
            random.seed(seed)
        random.shuffle(teams)

        assigned = {}

        def recurse():
            if len(assigned) == n:
                return True

            cand_map = {}
            for t in teams:
                if t in assigned:
                    continue
                cand = []
                for g in GROUPS:
                    if g in assigned.values():
                        continue
                    if continent_ok_for_group_with_state(gs, g, t):
                        cand.append(g)
                cand_map[t] = cand

            for t, c in cand_map.items():
                if not c:
                    return False

            team_chosen = min(cand_map.keys(), key=lambda x: (len(cand_map[x]), random.random()))
            candidates = cand_map[team_chosen][:]
            random.shuffle(candidates)

            for g in candidates:
                gs[g].append(team_chosen)
                assigned[team_chosen] = g
                if recurse():
                    return True
                gs[g].pop()
                assigned.pop(team_chosen, None)

            return False

        return gs if recurse() else None

    for a in range(max_attempts):
        result = try_once(random.randint(0, 10**9))
        if result is not None:
            return result

    return None


# ---------------------------
# UI 样式
# ---------------------------
st.markdown("""
<style>
body { background-color: #0b0b0b; color: #ddd; }
.big { color:#FFD700; font-size:32px; font-weight:700; text-align:center; margin-bottom:10px; }
.box { background:#111; border:1px solid #333; border-radius:8px; padding:12px; }
.group-card { background:#121212; border:1px solid #2b2b2b; border-radius:8px; padding:8px; margin:6px; }
.team { color:#fff; font-size:14px; padding:2px 0; }
.small { color:#999; font-size:12px; }
.btn { background:#FFD700; color:#111; font-weight:700; }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="big">⚽ 2026 世界杯抽签（修正版 — 严格洲际规则）</div>', unsafe_allow_html=True)


# ---------------------------
# UI Layout
# ---------------------------
col1, col2 = st.columns([1, 2])

with col1:
    st.markdown("<div class='box'>", unsafe_allow_html=True)
    st.markdown("**当前档位**", unsafe_allow_html=True)
    st.write(f"POT {st.session_state.pot_index}（已抽完 {st.session_state.pot_index} 档 / 共 4 档）")
    st.write("规则：非 UEFA 每组最多 1 支；UEFA 每组最多 2 支。")
    st.markdown("</div>", unsafe_allow_html=True)

    # -------------------
    # 👉 只保留“抽取下一档（12队）”按钮
    # -------------------
    if st.button("🎯 抽取下一档（12 支球队）", key="draw_pot"):
        if st.session_state.pot_index >= 4:
            st.info("所有档位已抽完。点【重新抽签】以重置。")
        else:
            pot_name = f"POT{st.session_state.pot_index+1}"
            pot_list = st.session_state.pots[pot_name][:]

            new_state = assign_pot_via_backtrack(
                pot_list,
                deepcopy(st.session_state.groups),
                max_attempts=500
            )

            if new_state is None:
                st.error("⚠ 无法找到合法分配，请重新抽签。")
            else:
                st.session_state.groups = new_state
                st.session_state.pot_index += 1
                st.success(f"✨ 已成功抽取 {pot_name}")

    if st.button("🔄 重新抽签"):
        st.session_state.groups = {g: [] for g in GROUPS}
        st.session_state.pots = {p: random.sample(teams, len(teams)) for p, teams in POTS.items()}
        st.session_state.pot_index = 0
        st.experimental_rerun()


with col2:
    st.markdown("<div class='box'>", unsafe_allow_html=True)
    st.markdown("**当前小组情况**", unsafe_allow_html=True)

    cols = st.columns(4)
    for idx, g in enumerate(GROUPS):
        with cols[idx % 4]:
            teams = st.session_state.groups[g]
            html = f"<div class='group-card'><div style='font-weight:700;color:#FFD700'>{g} 组</div>"
            for t in teams:
                html += f"<div class='team'>{t}</div>"
            html += "</div>"
            st.markdown(html, unsafe_allow_html=True)

    st.markdown("</div>", unsafe_allow_html=True)
