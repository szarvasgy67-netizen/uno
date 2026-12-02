import streamlit as st
import random

st.set_page_config(page_title="UNO - Gépi ellenfelek", page_icon="🃏", layout="centered")

COLORS = ["Piros", "Kék", "Zöld", "Sárga"]
COLOR_EMOJIS = {"Piros": "🟥", "Kék": "🟦", "Zöld": "🟩", "Sárga": "🟨", "Fekete": "⬛"}
VALUES = ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "+2", "Kimaradsz", "Megfordítás"]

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

def init_game(num_bots):
    total_players = 1 + num_bots
    num_decks = 2 if total_players > 4 else 1
    
    players = ["Te"] + [f"Gép {i}" for i in range(1, num_bots + 1)]
    deck = create_deck(num_decks)
    
    hands = {p: [deck.pop() for _ in range(7)] for p in players}
    
    # Kezdőlap ne legyen akciókártya vagy fekete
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
    st.session_state.pending_wild_idx = None
    st.session_state.logs = [f"Játék elindult ({total_players} fő, {num_decks} pakli). Te kezdesz!"]

def add_log(msg):
    st.session_state.logs.insert(0, msg)
    st.session_state.logs = st.session_state.logs[:6]  # Csak az utolsó 6 eseményt tartjuk meg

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
    card = hand.pop(card_idx)
    cards_played = [card]
    
    # Ha van még egy teljesen egyforma lap, automatikusan lerakja!
    if card in hand:
        hand.remove(card)
        cards_played.append(card)
    
    count = len(cards_played)
    st.session_state.top_card = card
    st.session_state.active_color = chosen_color if card[0] == "Fekete" else card[0]
    
    # Győzelem ellenőrzése
    if len(hand) == 0:
        st.session_state.winner = player
        add_log(f"🏆 {player} megnyerte a játékot!")
        return

    extra_msg = " (Dupla lapot rakott!)" if count == 2 else ""
    card_label = f"{COLOR_EMOJIS[card[0]]} {card[0]} {card[1]}"
    
    if card[1] == "Megfordítás":
        if len(st.session_state.players) == 2:
            next_turn(steps=1 + count)
            add_log(f"{player}: {card_label}{extra_msg} -> Újra ő jön!")
        else:
            if count % 2 == 1:
                st.session_state.direction *= -1
            next_turn(steps=1)
            add_log(f"{player}: {card_label}{extra_msg} -> Irányváltás!")
            
    elif card[1] == "Kimaradsz":
        next_turn(steps=1 + count)
        add_log(f"{player}: {card_label}{extra_msg} -> Kimaradás!")
        
    elif card[1] == "+2":
        next_turn(steps=1)
        victim = st.session_state.players[st.session_state.turn_idx]
        draw_cards(victim, 2 * count)
        next_turn(steps=1)
        add_log(f"{player}: {card_label}{extra_msg} -> {victim} húzott {2 * count} lapot és kimarad!")
        
    elif card[1] == "+4":
        next_turn(steps=1)
        victim = st.session_state.players[st.session_state.turn_idx]
        draw_cards(victim, 4 * count)
        next_turn(steps=1)
        add_log(f"{player}: {card_label} (új szín: {chosen_color}){extra_msg} -> {victim} húzott {4 * count} lapot!")
        
    elif card[1] == "Joker":
        next_turn(steps=1)
        add_log(f"{player}: {card_label}{extra_msg} -> Új szín: {chosen_color}!")
        
    else:
        next_turn(steps=1)
        add_log(f"{player}: {card_label}{extra_msg}")

def process_bot_turns():
    # Addig lépnek a gépek, amíg újra "Te" kerülsz sorra, vagy valaki nyer
    while st.session_state.winner is None and st.session_state.players[st.session_state.turn_idx] != "Te":
        bot = st.session_state.players[st.session_state.turn_idx]
        hand = st.session_state.hands[bot]
        
        playable_indices = [i for i, c in enumerate(hand) if is_valid_play(c)]
        
        if playable_indices:
            chosen_idx = random.choice(playable_indices)
            chosen_card = hand[chosen_idx]
            
            chosen_color = None
            if chosen_card[0] == "Fekete":
                # A gép azt a színt választja, amiből a legtöbb van neki
                color_counts = {c: sum(1 for card in hand if card[0] == c) for c in COLORS}
                chosen_color = max(color_counts, key=color_counts.get)
                
            execute_play(bot, chosen_idx, chosen_color)
        else:
            draw_cards(bot, 1)
            add_log(f"{bot} nem tudott rakni, húzott 1 lapot.")
            next_turn(steps=1)

# --- OLDALSÁV: BEÁLLÍTÁSOK ---
with st.sidebar:
    st.header("⚙️ Játék beállítások")
    num_bots = st.slider("Gépi ellenfelek száma", min_value=1, max_value=7, value=3)
    total_p = num_bots + 1
    st.caption(f"Összes játékos: **{total_p} fő** ({'2 pakli' if total_p > 4 else '1 pakli'})")
    
    if st.button("🔄 Új játék indítása", type="primary", use_container_width=True):
        init_game(num_bots)
        st.rerun()

# Első indításkor alapértelmezett 3 ellenféllel indul
if "players" not in st.session_state:
    init_game(3)

# --- FŐ FELÜLET ---
st.title("🃏 UNO")

# Játék vége kijelzés
if st.session_state.winner:
    if st.session_state.winner == "Te":
        st.balloons()
        st.success("🎉 Gratulálok, megnyerted a játékot!")
    else:
        st.error(f"💀 {st.session_state.winner} nyert!")
    if st.button("Még egy kör ugyanezekkel"):
        init_game(len(st.session_state.players) - 1)
        st.rerun()

# Játékosok állapota és sorrendje
dir_text = "➡️ Jobbra (óramutató szerint)" if st.session_state.direction == 1 else "⬅️ Balra (fordított irány)"
st.caption(f"Kör iránya: **{dir_text}** | Paklik száma: **{st.session_state.num_decks}**")

cols = st.columns(len(st.session_state.players))
for idx, p in enumerate(st.session_state.players):
    is_active = (idx == st.session_state.turn_idx) and (st.session_state.winner is None)
    label = f"🟢 {p}" if is_active else p
    cols[idx].metric(label, f"{len(st.session_state.hands[p])} lap")

# Asztal közepe
top = st.session_state.top_card
act_col = st.session_state.active_color
st.markdown(f"### Asztalon: {COLOR_EMOJIS[top[0]]} {top[0]} {top[1]}  |  Aktív szín: {COLOR_EMOJIS[act_col]} **{act_col}**")

# Eseménynapló (hogy lásd, mit léptek a gépek)
with st.expander("📜 Legutóbbi lépések", expanded=True):
    for log_entry in st.session_state.logs:
        st.write(f"• {log_entry}")

st.divider()

# Színválasztó felület Joker / +4 esetén
if st.session_state.winner is None and st.session_state.pending_wild_idx is not None:
    st.warning("🎨 Válassz színt a kártyádhoz:")
    c_cols = st.columns(4)
    for i, col_name in enumerate(COLORS):
        if c_cols[i].button(f"{COLOR_EMOJIS[col_name]} {col_name}", use_container_width=True):
            idx_to_play = st.session_state.pending_wild_idx
            st.session_state.pending_wild_idx = None
            execute_play("Te", idx_to_play, chosen_color=col_name)
            process_bot_turns()
            st.rerun()
    if st.button("Mégse"):
        st.session_state.pending_wild_idx = None
        st.rerun()
    st.stop()

# Saját lapok
if st.session_state.winner is None:
    st.subheader("A te lapjaid:")
    my_hand = st.session_state.hands["Te"]
    
    hand_cols = st.columns(min(len(my_hand), 5))
    for i, card in enumerate(my_hand):
        col = hand_cols[i % 5]
        label = f"{COLOR_EMOJIS[card[0]]} {card[1]}"
        can_play = is_valid_play(card)
        
        if col.button(label, key=f"card_{i}_{card[0]}_{card[1]}", disabled=not can_play, use_container_width=True):
            if card[0] == "Fekete":
                st.session_state.pending_wild_idx = i
                st.rerun()
            else:
                execute_play("Te", i)
                process_bot_turns()
                st.rerun()

    st.write("")
    if st.button("📥 Húzás a pakliból (Passz)"):
        draw_cards("Te", 1)
        add_log("Te húztál 1 lapot.")
        next_turn(steps=1)
        process_bot_turns()
        st.rerun()
