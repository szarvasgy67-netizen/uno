)import streamlit as st
import random

st.set_page_config(page_title="UNO", page_icon="🃏", layout="wide")

st.markdown("""
    <style>
        .block-container {
            padding-top: 3.5rem;
            padding-bottom: 1.5rem;
            padding-left: 2rem;
            padding-right: 2rem;
        }
        div[data-testid="stMetric"] {
            padding: 6px 10px;
            background-color: rgba(128, 128, 128, 0.08);
            border-radius: 6px;
        }
        div[data-testid="stMetricValue"] {
            font-size: 1.15rem;
        }
        div[data-testid="stMetricDelta"] {
            font-size: 0.85rem;
        }
        .stButton > button {
            padding: 0.35rem 0.4rem;
            font-size: 0.95rem;
            min-height: 2.4rem;
        }
    </style>
""", unsafe_allow_html=True)

COLORS = ["Piros", "Kék", "Zöld", "Sárga"]
COLOR_EMOJIS = {"Piros": "🟥", "Kék": "🟦", "Zöld": "🟩", "Sárga": "🟨", "Fekete": "⬛"}
VALUES = ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "+2", "Kimaradsz", "Megfordítás"]

def get_card_points(card):
    val = card[1]
    if val in ["Joker", "+4"]:
        return 50
    elif val in ["+2", "Kimaradsz", "Megfordítás"]:
        return 20
    else:
        return int(val)

def calculate_hand_points(hand):
    return sum(get_card_points(c) for c in hand)

def create_deck(num_decks=1):
    deck = []
    for _ in range(num_decks):
        for color in COLORS:
            for val in VALUES:
                deck.append((color, val))
                if val != "0":
                    deck.append((color, val))
        for _ in range(4):
            deck.append(("Fekete", "Joker"))
            deck.append(("Fekete", "+4"))
    random.shuffle(deck)
    return deck

def init_game(num_bots, reset_scores=True):
    total_players = 1 + num_bots
    num_decks = 2 if total_players > 4 else 1
    
    players = ["Te"] + [f"Gép {i}" for i in range(1, num_bots + 1)]
    deck = create_deck(num_decks)
    hands = {p: [deck.pop() for _ in range(7)] for p in players}
    
    top = deck.pop()
    while top[0] == "Fekete" or top[1] in ["+2", "Kimaradsz", "Megfordítás"]:
        deck.insert(0, top)
        top = deck.pop()
        
    st.session_state.players = players
    st.session_state.hands = hands
    st.session_state.deck = deck
    st.session_state.num_decks = num_decks
    st.session_state.top_card = top
    st.session_state.active_color = top[0]
    st.session_state.turn_idx = 0
    st.session_state.direction = 1
    st.session_state.winner = None
    st.session_state.round_summary = None
    st.session_state.pending_wild_idx = None
    
    if reset_scores or "scores" not in st.session_state or set(st.session_state.scores.keys()) != set(players):
        st.session_state.scores = {p: 0 for p in players}
        st.session_state.round_num = 1
    else:
        st.session_state.round_num += 1
        
    st.session_state.logs = [f"{st.session_state.round_num}. kör elindult ({total_players} fő, {num_decks} pakli). Te kezdesz!"]

def finish_round(winner):
    st.session_state.winner = winner
    round_details = {}
    winner_gain = 0
    
    for p in st.session_state.players:
        if p != winner:
            penalty = calculate_hand_points(st.session_state.hands[p])
            winner_gain += penalty
            st.session_state.scores[p] -= penalty
            round_details[p] = {
                "Kézben maradt": len(st.session_state.hands[p]),
                "Kör pontszáma": f"-{penalty}" if penalty > 0 else "0",
                "Összpontszám": st.session_state.scores[p]
            }
            
    st.session_state.scores[winner] += winner_gain
    
    summary_list = [{
        "Játékos": f"🏆 {winner}",
        "Kézben maradt": 0,
        "Kör pontszáma": f"+{winner_gain}",
        "Összpontszám": st.session_state.scores[winner]
    }]
    for p in st.session_state.players:
        if p != winner:
            summary_list.append({
                "Játékos": p,
                **round_details[p]
            })
            
    st.session_state.round_summary = summary_list
    add_log(f"🏆 {winner} megnyerte a kört (+{winner_gain} pont)!")

def add_log(msg):
    st.session_state.logs.insert(0, msg)
    st.session_state.logs = st.session_state.logs[:8]

def draw_cards(player, count=1):
    for _ in range(count):
        if not st.session_state.deck:
            st.session_state.deck = create_deck(st.session_state.num_decks)
        st.session_state.hands[player].append(st.session_state.deck.pop())

def is_valid_play(card):
    if card[0] == "Fekete":
        return True
    return card[0] == st.session_state.active_color or card[1] == st.session_state.top_card[1]

def next_turn(steps=1):
    n = len(st.session_state.players)
    st.session_state.turn_idx = (st.session_state.turn_idx + steps * st.session_state.direction) % n
def execute_play(player, card_idx, chosen_color=None):
    hand = st.session_state.hands[player]
    selected_card = hand.pop(card_idx)
    cards_played = [selected_card]
    
    # Az összes ugyanolyan értékű/számú lapot egyszerre lerakja (színtől függetlenül)
    same_value_cards = [c for c in hand if c[1] == selected_card[1]]
    for c in same_value_cards:
        hand.remove(c)
        cards_played.append(c)
    
    count = len(cards_played)
    st.session_state.top_card = selected_card
    st.session_state.active_color = chosen_color if selected_card[0] == "Fekete" else selected_card[0]
    
    is_win = (len(hand) == 0)

    extra_msg = f" ({count} db egyszerre!)" if count > 1 else ""
    card_label = f"{COLOR_EMOJIS[selected_card[0]]} {selected_card[1]}"
    
    if selected_card[1] == "Megfordítás":
        if len(st.session_state.players) == 2:
            next_turn(steps=1 + count)
            add_log(f"{player}: {card_label}{extra_msg} -> Újra ő jön")
        else:
            if count % 2 == 1:
                st.session_state.direction *= -1
            next_turn(steps=1)
            add_log(f"{player}: {card_label}{extra_msg} -> Irányváltás")
            
    elif selected_card[1] == "Kimaradsz":
        next_turn(steps=1 + count)
        add_log(f"{player}: {card_label}{extra_msg} -> Kimaradás")
        
    elif selected_card[1] == "+2":
        next_turn(steps=1)
        victim = st.session_state.players[st.session_state.turn_idx]
        draw_cards(victim, 2 * count)
        next_turn(steps=1)
        add_log(f"{player}: {card_label}{extra_msg} -> {victim} +{2 * count} lap")
        
    elif selected_card[1] == "+4":
        next_turn(steps=1)
        victim = st.session_state.players[st.session_state.turn_idx]
        draw_cards(victim, 4 * count)
        next_turn(steps=1)
        add_log(f"{player}: {card_label} ({chosen_color}){extra_msg} -> {victim} +{4 * count} lap")
        
    elif selected_card[1] == "Joker":
        next_turn(steps=1)
        add_log(f"{player}: {card_label}{extra_msg} -> Szín: {chosen_color}")
        
    else:
        next_turn(steps=1)
        add_log(f"{player}: {card_label}{extra_msg}")

    if is_win:
        finish_round(player)

def process_bot_turns():
    while st.session_state.winner is None and st.session_state.players[st.session_state.turn_idx] != "Te":
        bot = st.session_state.players[st.session_state.turn_idx]
        hand = st.session_state.hands[bot]
        
        playable_indices = [i for i, c in enumerate(hand) if is_valid_play(c)]
        
        if playable_indices:
            chosen_idx = random.choice(playable_indices)
            chosen_card = hand[chosen_idx]
            
            chosen_color = None
            if chosen_card[0] == "Fekete":
                color_counts = {c: sum(1 for card in hand if card[0] == c) for c in COLORS}
                chosen_color = max(color_counts, key=color_counts.get)
                
            execute_play(bot, chosen_idx, chosen_color)
        else:
            draw_cards(bot, 1)
            add_log(f"{bot}: húzott 1 lapot")
            next_turn(steps=1)

# --- OLDALSÁV: BEÁLLÍTÁSOK ---
with st.sidebar:
    st.header("⚙️ Beállítások")
    num_bots = st.slider("Gépi ellenfelek száma", min_value=1, max_value=7, value=3)
    total_p = num_bots + 1
    st.caption(f"Összes játékos: **{total_p} fő** ({'2 pakli' if total_p > 4 else '1 pakli'})")
    
    if st.button("🔄 Új bajnokság (Nullázás)", type="primary", use_container_width=True):
        init_game(num_bots, reset_scores=True)
        st.rerun()

    st.divider()
    st.subheader("📊 Pontértékek")
    st.markdown("""
    * **0–9:** Névérték (0–9 p)
    * **+2 / Kimarad / Fordít:** 20 p
    * **Joker / +4:** 50 p
    """)

if "players" not in st.session_state or "round_num" not in st.session_state:
    init_game(3, reset_scores=True)

# --- FŐ FELÜLET ---
dir_text = "➡️ Jobbra" if st.session_state.direction == 1 else "⬅️ Balra"
st.markdown(f"#### 🃏 UNO — {st.session_state.round_num}. kör  |  Irány: **{dir_text}**  |  Paklik: **{st.session_state.num_decks}**")

p_cols = st.columns(len(st.session_state.players))
for idx, p in enumerate(st.session_state.players):
    is_active = (idx == st.session_state.turn_idx) and (st.session_state.winner is None)
    label = f"🟢 {p}" if is_active else p
    score = st.session_state.scores[p]
    p_cols[idx].metric(label, f"{len(st.session_state.hands[p])} lap", f"{score} p")

# --- KÖR VÉGI EREDMÉNYTÁBLÁZAT ---
if st.session_state.winner:
    st.divider()
    res_col1, res_col2 = st.columns([2, 1])
    with res_col1:
        if st.session_state.winner == "Te":
            st.balloons()
            st.success("🎉 Gratulálok, megnyerted ezt a kört!")
        else:
            st.error(f"💀 {st.session_state.winner} nyerte ezt a kört!")
        st.table(st.session_state.round_summary)
        if st.button("▶️ Következő kör indítása (Pontok megtartása)", type="primary"):
            init_game(len(st.session_state.players) - 1, reset_scores=False)
            st.rerun()
            
    with res_col2:
        st.markdown("**🔍 Kézben maradt lapok:**")
        for p in st.session_state.players:
            if p != st.session_state.winner:
                rem_cards = [f"{COLOR_EMOJIS[c[0]]} {c[1]}" for c in st.session_state.hands[p]]
                st.write(f"**{p}:** {', '.join(rem_cards)}")
    st.stop()

st.divider()

# --- KÉT OSZLOPOS JÁTÉKTÉR ---
left_col, right_col = st.columns([3.2, 1.3])

with left_col:
    top = st.session_state.top_card
    act_col = st.session_state.active_color
    
    t_col1, t_col2, t_col3 = st.columns([1.4, 1.4, 1.2])
    t_col1.markdown(f"**Asztalon:** {COLOR_EMOJIS[top[0]]} **{top[0]} {top[1]}**")
    t_col2.markdown(f"**Aktív szín:** {COLOR_EMOJIS[act_col]} **{act_col}**")
    with t_col3:
        if st.button("📥 Húzás (Passz)", use_container_width=True, disabled=(st.session_state.pending_wild_idx is not None)):
            draw_cards("Te", 1)
            add_log("Te: húztál 1 lapot")
            next_turn(steps=1)
            process_bot_turns()
            st.rerun()

    if st.session_state.pending_wild_idx is not None:
        st.warning("🎨 Válassz színt a kártyádhoz:")
        c_cols = st.columns(5)
        for i, col_name in enumerate(COLORS):
            if c_cols[i].button(f"{COLOR_EMOJIS[col_name]} {col_name}", use_container_width=True):
                idx_to_play = st.session_state.pending_wild_idx
                st.session_state.pending_wild_idx = None
                execute_play("Te", idx_to_play, chosen_color=col_name)
                process_bot_turns()
                st.rerun()
        if c_cols[4].button("Mégse", use_container_width=True):
            st.session_state.pending_wild_idx = None
            st.rerun()
    else:
        my_hand = st.session_state.hands["Te"]
        color_order = {"Piros": 0, "Kék": 1, "Zöld": 2, "Sárga": 3, "Fekete": 4}
        sorted_indices = sorted(range(len(my_hand)), key=lambda idx: (color_order[my_hand[idx][0]], my_hand[idx][1]))
        
        st.markdown(f"**A te lapjaid ({len(my_hand)} db):**")
        
        cards_per_row = 8
        hand_cols = st.columns(cards_per_row)
        for pos, orig_idx in enumerate(sorted_indices):
            card = my_hand[orig_idx]
            col = hand_cols[pos % cards_per_row]
            label = f"{COLOR_EMOJIS[card[0]]} {card[1]}"
            can_play = is_valid_play(card)
            
            if col.button(label, key=f"c_{orig_idx}_{card[0]}_{card[1]}", disabled=not can_play, use_container_width=True):
                if card[0] == "Fekete":
                    st.session_state.pending_wild_idx = orig_idx
                    st.rerun()
                else:
                    execute_play("Te", orig_idx)
                    process_bot_turns()
                    st.rerun()

with right_col:
    st.markdown("**📜 Legutóbbi lépések**")
    for log_entry in st.session_state.logs:
        st.caption(f"• {log_entry}")
