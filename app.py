import streamlit as st
import random

st.set_page_config(page_title="Mini UNO", page_icon="🃏")

# Színek és értékek
COLORS = ["Piros", "Kék", "Zöld", "Sárga"]
COLOR_EMOJIS = {"Piros": "🟥", "Kék": "🟦", "Zöld": "🟩", "Sárga": "🟨"}
VALUES = ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "+2", "Kimaradsz"]

def create_deck():
    deck = []
    for color in COLORS:
        for val in VALUES:
            deck.append((color, val))
            if val != "0":
                deck.append((color, val))
    random.shuffle(deck)
    return deck

def is_valid_play(card, top_card):
    # Szín vagy érték egyezik
    return card[0] == top_card[0] or card[1] == top_card[1]

def init_game():
    deck = create_deck()
    st.session_state.player_hand = [deck.pop() for _ in range(7)]
    st.session_state.ai_hand = [deck.pop() for _ in range(7)]
    
    # Kezdőlap ne legyen akciókártya
    top = deck.pop()
    while top[1] in ["+2", "Kimaradsz"]:
        deck.insert(0, top)
        top = deck.pop()
        
    st.session_state.top_card = top
    st.session_state.deck = deck
    st.session_state.turn = "player"
    st.session_state.message = "Te jössz! Válassz egy lapot, vagy húzz!"
    st.session_state.game_over = False

# Játék inicializálása első indításkor
if "deck" not in st.session_state:
    init_game()

def draw_card(hand):
    if not st.session_state.deck:
        st.session_state.deck = create_deck()
    hand.append(st.session_state.deck.pop())

def ai_turn():
    if st.session_state.game_over:
        return
    
    top = st.session_state.top_card
    playable = [c for c in st.session_state.ai_hand if is_valid_play(c, top)]
    
    if playable:
        chosen = random.choice(playable)
        st.session_state.ai_hand.remove(chosen)
        st.session_state.top_card = chosen
        st.session_state.message = f"A gép ezt rakta: {COLOR_EMOJIS[chosen[0]]} {chosen[0]} {chosen[1]}"
        
        if len(st.session_state.ai_hand) == 0:
            st.session_state.message = "💀 A gép nyert! Elfogyott a lapja."
            st.session_state.game_over = True
            return

        # Akciókártyák kezelése
        if chosen[1] == "+2":
            draw_card(st.session_state.player_hand)
            draw_card(st.session_state.player_hand)
            st.session_state.message += " -> Húztál 2 lapot, és a gép jön újra!"
            ai_turn()
        elif chosen[1] == "Kimaradsz":
            st.session_state.message += " -> Kimaradsz, a gép jön újra!"
            ai_turn()
        else:
            st.session_state.turn = "player"
    else:
        draw_card(st.session_state.ai_hand)
        st.session_state.message = "A gép nem tudott rakni, ezért húzott egyet. Te jössz!"
        st.session_state.turn = "player"

def play_player_card(index):
    card = st.session_state.player_hand[index]
    if is_valid_play(card, st.session_state.top_card):
        st.session_state.player_hand.pop(index)
        st.session_state.top_card = card
        
        if len(st.session_state.player_hand) == 0:
            st.session_state.message = "🎉 Gratulálok, nyertél!"
            st.session_state.game_over = True
            return

        if card[1] == "+2":
            draw_card(st.session_state.ai_hand)
            draw_card(st.session_state.ai_hand)
            st.session_state.message = "A gép húzott 2 lapot, és te jössz újra!"
        elif card[1] == "Kimaradsz":
            st.session_state.message = "A gép kimarad, te jössz újra!"
        else:
            st.session_state.turn = "ai"
            ai_turn()
    else:
        st.warning("Ezt a lapot nem rakhatod erre!")

# --- FELÜLET (UI) ---
st.title("🃏 Mini UNO")

if st.button("🔄 Új játék"):
    init_game()
    st.rerun()

st.info(st.session_state.message)

# Asztal állapota
col1, col2 = st.columns(2)
with col1:
    top = st.session_state.top_card
    st.metric("Legfelső lap az asztalon", f"{COLOR_EMOJIS[top[0]]} {top[0]} {top[1]}")
with col2:
    st.metric("Gép lapjainak száma", f"{len(st.session_state.ai_hand)} db")

st.divider()

# Játékos keze
st.subheader("A te lapjaid:")

if not st.session_state.game_over:
    # Lapok megjelenítése gombokként oszlopokban
    cols = st.columns(min(len(st.session_state.player_hand), 5))
    for i, card in enumerate(st.session_state.player_hand):
        col = cols[i % 5]
        label = f"{COLOR_EMOJIS[card[0]]} {card[1]}"
        if col.button(label, key=f"card_{i}", use_container_width=True):
            play_player_card(i)
            st.rerun()

    st.write("")
    if st.button("📥 Húzás a pakliból"):
        draw_card(st.session_state.player_hand)
        st.session_state.message = "Húztál egy lapot."
        st.session_state.turn = "ai"
        ai_turn()
        st.rerun()
