import streamlit as st
import random
import time

st.set_page_config(page_title="Multiplayer UNO", page_icon="🃏", layout="centered")

COLORS = ["Piros", "Kék", "Zöld", "Sárga"]
COLOR_EMOJIS = {"Piros": "🟥", "Kék": "🟦", "Zöld": "🟩", "Sárga": "🟨", "Fekete": "⬛"}
VALUES = ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "+2", "Kimaradsz", "Megfordítás"]

# Közös játékállapot minden csatlakozó játékosnak
@st.cache_resource
def get_game_state():
    return {
        "players": [],          # Játékosnevek listája
        "hands": {},            # {név: [(szín, érték), ...]}
        "deck": [],
        "top_card": None,
        "active_color": None,   # Joker / +4 után választott szín
        "turn_idx": 0,
        "direction": 1,         # 1 = óramutatóval egyező, -1 = fordított
        "started": False,
        "winner": None,
        "log": "Várakozás a játékosokra..."
    }

state = get_game_state()

def create_deck():
    deck = []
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

def draw_cards(player, count=1):
    for _ in range(count):
        if not state["deck"]:
            state["deck"] = create_deck()
        state["hands"][player].append(state["deck"].pop())

def is_valid_play(card):
    if card[0] == "Fekete":
        return True
    return card[0] == state["active_color"] or card[1] == state["top_card"][1]

def next_turn(steps=1):
    n = len(state["players"])
    state["turn_idx"] = (state["turn_idx"] + steps * state["direction"]) % n

def start_game():
    state["deck"] = create_deck()
    state["hands"] = {p: [] for p in state["players"]}
    for p in state["players"]:
        draw_cards(p, 7)
    
    top = state["deck"].pop()
    while top[0] == "Fekete" or top[1] in ["+2", "Kimaradsz", "Megfordítás"]:
        state["deck"].insert(0, top)
        top = state["deck"].pop()
        
    state["top_card"] = top
    state["active_color"] = top[0]
    state["turn_idx"] = 0
    state["direction"] = 1
    state["started"] = True
    state["winner"] = None
    state["log"] = f"A játék elindult! {state['players'][0]} kezd."

def execute_play(player, card_idx, chosen_color=None):
    hand = state["hands"][player]
    card = hand.pop(card_idx)
    cards_played = [card]
    
    # Ha van még egy teljesen egyforma lap, automatikusan lerakja!
    if card in hand:
        hand.remove(card)
        cards_played.append(card)
    
    count = len(cards_played)
    state["top_card"] = card
    state["active_color"] = chosen_color if card[0] == "Fekete" else card[0]
    
    # Győzelem ellenőrzése
    if len(hand) == 0:
        state["winner"] = player
        state["log"] = f"🏆 {player} megnyerte a játékot!"
        return

    extra_msg = f" (Dupla lap! Mindkettőt lerakta!)" if count == 2 else ""
    
    # Akciókártyák hatása (ha duplán rakta, duplán hat!)
    if card[1] == "Megfordítás":
        if len(state["players"]) == 2:
            # 2 főnél a megfordítás olyan, mint a kimaradás
            next_turn(steps=1 + count)
            state["log"] = f"{player} lerakta: Megfordítás{extra_msg}. Újra ő jön!"
        else:
            if count % 2 == 1:
                state["direction"] *= -1
            next_turn(steps=1)
            state["log"] = f"{player} irányt váltott{extra_msg}!"
            
    elif card[1] == "Kimaradsz":
        next_turn(steps=1 + count)
        state["log"] = f"{player} kimaradást rakott{extra_msg}!"
        
    elif card[1] == "+2":
        next_turn(steps=1)
        victim = state["players"][state["turn_idx"]]
        draw_cards(victim, 2 * count)
        next_turn(steps=1)
        state["log"] = f"{player} +2-t rakott{extra_msg}! {victim} húzott {2 * count} lapot és kimarad."
        
    elif card[1] == "+4":
        next_turn(steps=1)
        victim = state["players"][state["turn_idx"]]
        draw_cards(victim, 4 * count)
        next_turn(steps=1)
        state["log"] = f"{player} +4-et rakott (új szín: {chosen_color}){extra_msg}! {victim} húzott {4 * count} lapot."
        
    elif card[1] == "Joker":
        next_turn(steps=1)
        state["log"] = f"{player} Jokert rakott{extra_msg}! Új szín: {chosen_color}."
        
    else:
        next_turn(steps=1)
        state["log"] = f"{player} lerakta: {card[0]} {card[1]}{extra_msg}."

# --- FELÜLET (UI) ---
st.title("🃏 Multiplayer UNO")

# Játékos azonosítása a saját böngészőjében
if "my_name" not in st.session_state:
    st.session_state.my_name = ""
if "pending_wild_idx" not in st.session_state:
    st.session_state.pending_wild_idx = None

# Oldalsáv: Reset lehetőség
with st.sidebar:
    st.header("Beállítások")
    if st.button("🗑️ Teljes szoba törlése / Új parti"):
        state.clear()
        state.update(get_game_state())
        st.session_state.pending_wild_idx = None
        st.rerun()

# 1. BELÉPÉS A LOBBIBA
if not st.session_state.my_name:
    name_input = st.text_input("Add meg a neved a csatlakozáshoz:")
    if st.button("Csatlakozás"):
        clean_name = name_input.strip()
        if clean_name:
            if not state["started"] and clean_name not in state["players"] and len(state["players"]) < 4:
                state["players"].append(clean_name)
                st.session_state.my_name = clean_name
                st.rerun()
            elif clean_name in state["players"]:
                # Visszacsatlakozás ugyanazzal a névvel
                st.session_state.my_name = clean_name
                st.rerun()
            else:
                st.error("A játék már elindult, vagy megtelt a szoba (max. 4 fő)!")
    st.stop()

me = st.session_state.my_name

# Automatikusan frissülő játéktér (2 másodpercenként szinkronizál)
@st.fragment(run_every="2s")
def game_board():
    # Váróterem (Lobby)
    if not state["started"]:
        st.subheader("Váróterem")
        st.write(f"Csatlakozott játékosok ({len(state['players'])}/4): **{', '.join(state['players'])}**")
        st.caption("Küldd el az oldal linkjét a többieknek, hogy csatlakozzanak!")
        
        if len(state["players"]) >= 2:
            if st.button("🚀 Játék indítása", type="primary"):
                start_game()
                st.rerun()
        else:
            st.info("Legalább 2 játékos kell az indításhoz.")
        return

    # Játék vége
    if state["winner"]:
        st.success(f"🎉 {state['winner']} NYERT!")
        if st.button("🔄 Visszavágó ugyanazokkal"):
            start_game()
            st.rerun()
        return

    # Aktív játékmenet
    current_player = state["players"][state["turn_idx"]]
    is_my_turn = (current_player == me)

    st.info(f"📢 {state['log']}")

    # Játékosok sorrendje és lapszáma
    dir_icon = "➡️" if state["direction"] == 1 else "⬅️"
    status_cols = st.columns(len(state["players"]))
    for idx, p in enumerate(state["players"]):
        marker = "🟢 " if idx == state["turn_idx"] else ""
        status_cols[idx].metric(f"{marker}{p}", f"{len(state['hands'][p])} lap")
    st.caption(f"Kör iránya: {dir_icon}")

    # Asztal közepe
    top = state["top_card"]
    act_col = state["active_color"]
    st.markdown(f"### Asztalon: {COLOR_EMOJIS[top[0]]} {top[0]} {top[1]}  |  Aktív szín: {COLOR_EMOJIS[act_col]} **{act_col}**")

    st.divider()

    # Színválasztó ablak, ha Jokert vagy +4-et választottál
    if is_my_turn and st.session_state.pending_wild_idx is not None:
        st.warning("🎨 Válassz színt a kártyádhoz:")
        c_cols = st.columns(4)
        for i, col_name in enumerate(COLORS):
            if c_cols[i].button(f"{COLOR_EMOJIS[col_name]} {col_name}", use_container_width=True):
                idx_to_play = st.session_state.pending_wild_idx
                st.session_state.pending_wild_idx = None
                execute_play(me, idx_to_play, chosen_color=col_name)
                st.rerun()
        if st.button("Mégse"):
            st.session_state.pending_wild_idx = None
            st.rerun()
        return

    # Saját kéz megjelenítése
    st.subheader(f"A te lapjaid ({me}):" + (" — TE JÖSSZ!" if is_my_turn else " — Várj a sorodra..."))
    my_hand = state["hands"][me]
    
    if my_hand:
        cols = st.columns(min(len(my_hand), 5))
        for i, card in enumerate(my_hand):
            col = cols[i % 5]
            label = f"{COLOR_EMOJIS[card[0]]} {card[1]}"
            # Csak akkor kattintható, ha te jössz és szabályos a lap
            can_play = is_my_turn and is_valid_play(card)
            if col.button(label, key=f"c_{i}_{card[0]}_{card[1]}", disabled=not can_play, use_container_width=True):
                if card[0] == "Fekete":
                    st.session_state.pending_wild_idx = i
                    st.rerun()
                else:
                    execute_play(me, i)
                    st.rerun()

    st.write("")
    if is_my_turn:
        if st.button("📥 Passz / Húzás a pakliból"):
            draw_cards(me, 1)
            next_turn(steps=1)
            state["log"] = f"{me} húzott egy lapot."
            st.rerun()

game_board()
