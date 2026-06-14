import random

# ==================== DOMINO DRAWING ====================

PIP_ROWS = {
    0: ["     ", "     ", "     "],
    1: ["     ", "  o  ", "     "],
    2: ["o    ", "     ", "    o"],
    3: ["o    ", "  o  ", "    o"],
    4: ["o   o", "     ", "o   o"],
    5: ["o   o", "  o  ", "o   o"],
    6: ["o   o", "o   o", "o   o"],
}

def draw_domino(a, b):
    """Return 5 rows representing a horizontal domino."""
    return [
        "┌─────┬─────┐",
        f"│{PIP_ROWS[a][0]}│{PIP_ROWS[b][0]}│",
        f"│{PIP_ROWS[a][1]}│{PIP_ROWS[b][1]}│",
        f"│{PIP_ROWS[a][2]}│{PIP_ROWS[b][2]}│",
        "└─────┴─────┘",
    ]

def print_hand(hand):
    """Print all tiles in hand side by side with index labels."""
    if not hand:
        print("  (no tiles)")
        return
    all_rows = [[] for _ in range(5)]
    for d in hand:
        for i, r in enumerate(draw_domino(d[0], d[1])):
            all_rows[i].append(r)
    for row in all_rows:
        print("  " + "  ".join(row))
    nums = ""
    for i in range(len(hand)):
        nums += f"  [{i+1}]         "
    print(nums)

def print_board(board, board_left, board_right):
    """Print all tiles currently on the table."""
    if not board:
        print("  [ Board is empty ]")
        return
    display = []
    for d, flipped in board:
        a, b = (d[1], d[0]) if flipped else (d[0], d[1])
        display.append((a, b))
    all_rows = [[] for _ in range(5)]
    for a, b in display:
        for i, r in enumerate(draw_domino(a, b)):
            all_rows[i].append(r)
    for row in all_rows:
        print("  " + " ".join(row))
    print(f"  Left end: [{board_left}]   Right end: [{board_right}]")

# ==================== GAME LOGIC ====================

def make_deck():
    deck = [(i, j) for i in range(7) for j in range(i, 7)]
    random.shuffle(deck)
    return deck

def can_play(d, board_left, board_right, board_empty):
    if board_empty:
        return True
    return d[0] in (board_left, board_right) or d[1] in (board_left, board_right)

def place_domino(d, board, board_left, board_right, is_first):
    if is_first:
        board.append((d, False))
        return d[0], d[1]
    a, b = d
    if a == board_left:
        board.insert(0, (d, True));  return b, board_right
    elif b == board_left:
        board.insert(0, (d, False)); return a, board_right
    elif b == board_right:
        board.append((d, False));    return board_left, a
    elif a == board_right:
        board.append((d, True));     return board_left, b

def cpu_choose(hand, board_left, board_right, board_empty):
    """CPU picks the playable tile with the highest pip sum."""
    playable = [(i, d) for i, d in enumerate(hand)
                if can_play(d, board_left, board_right, board_empty)]
    if not playable:
        return -1
    return max(playable, key=lambda x: x[1][0] + x[1][1])[0]

def score_hand(hand):
    return sum(d[0] + d[1] for d in hand)

def divider():
    print("\n" + "─" * 62 + "\n")

# ==================== MAIN GAME ====================

def new_game():
    deck = make_deck()
    player_hand = deck[:7]
    cpu_hand    = deck[7:14]
    boneyard    = deck[14:]

    board      = []
    board_left = None
    board_right = None
    player_turn = True
    game_over   = False

    print("\n" + "=" * 62)
    print("              🁣  DOMINO  🁣")
    print("=" * 62)
    print("Rules: Play a tile that matches either end of the board.")
    print("First player to empty their hand wins!")
    print("=" * 62)

    # Start with the highest double in the player's hand
    start_idx, start_val = -1, -1
    for i, d in enumerate(player_hand):
        if d[0] == d[1] and d[0] > start_val:
            start_val, start_idx = d[0], i

    if start_idx >= 0:
        d = player_hand.pop(start_idx)
        board_left, board_right = place_domino(d, board, None, None, True)
        print(f"\nYou open with [{d[0]}-{d[1]}]. Your turn!")
        player_turn = True

    while not game_over:
        divider()
        print(f"📦 Boneyard: {len(boneyard)}   |   🤖 CPU tiles: {len(cpu_hand)}")
        divider()
        print("📋 Board:")
        print_board(board, board_left, board_right)
        divider()

        if player_turn:
            print("🎲 Your hand:")
            print_hand(player_hand)
            print()

            playable = [i for i, d in enumerate(player_hand)
                        if can_play(d, board_left, board_right, len(board) == 0)]

            if not playable:
                if boneyard:
                    print("⚠️  No playable tile! Drawing from boneyard...")
                    drawn = boneyard.pop()
                    player_hand.append(drawn)
                    print(f"   Drew: [{drawn[0]}-{drawn[1]}]")
                    input("\nPress Enter to continue...")
                    continue
                else:
                    print("⛔ No playable tile and boneyard is empty! CPU's turn.")
                    player_turn = False
                    if not any(can_play(d, board_left, board_right, False) for d in cpu_hand):
                        ps, cs = score_hand(player_hand), score_hand(cpu_hand)
                        print(f"\n🔒 Game blocked!  Your score: {ps}  |  CPU score: {cs}")
                        if ps < cs:
                            print("🎉 You win with fewer pips!")
                        elif cs < ps:
                            print("🤖 CPU wins with fewer pips!")
                        else:
                            print("🤝 It's a tie!")
                        game_over = True
                    continue

            while True:
                choice = input(
                    f"Choose a tile ({', '.join(str(i+1) for i in playable)})"
                    " or 0 to draw from boneyard: "
                ).strip()

                if choice == "0":
                    if boneyard:
                        drawn = boneyard.pop()
                        player_hand.append(drawn)
                        print(f"Drew: [{drawn[0]}-{drawn[1]}]")
                        break
                    else:
                        print("Boneyard is empty!")
                    continue

                if not choice.isdigit():
                    print("Please enter a number.")
                    continue

                idx = int(choice) - 1
                if idx < 0 or idx >= len(player_hand):
                    print("Invalid number.")
                    continue
                if idx not in playable:
                    print("That tile doesn't fit! Choose another.")
                    continue

                d = player_hand.pop(idx)
                board_left, board_right = place_domino(
                    d, board, board_left, board_right,
                    len(board) == 1 and board_left is None
                )
                print(f"\n✅ You played: [{d[0]}-{d[1]}]")
                break

            if not player_hand:
                print("\n🎉🎉  Congratulations! You win! 🎉🎉")
                game_over = True
                continue

            player_turn = False
            input("\nPress Enter for CPU's turn...")

        else:
            print("🤖 CPU is thinking...")
            cpu_idx = cpu_choose(cpu_hand, board_left, board_right, len(board) == 0)

            if cpu_idx == -1:
                if boneyard:
                    cpu_hand.append(boneyard.pop())
                    print("   CPU drew from the boneyard.")
                else:
                    print("   CPU cannot play!")
                    player_turn = True
                    continue
            else:
                d = cpu_hand.pop(cpu_idx)
                board_left, board_right = place_domino(
                    d, board, board_left, board_right, len(board) == 0
                )
                print(f"   CPU played: [{d[0]}-{d[1]}]")

            if not cpu_hand:
                print("\n🤖 CPU wins! It emptied its hand first.")
                game_over = True
                continue

            player_turn = True
            input("\nPress Enter for your turn...")

def main():
    while True:
        new_game()
        print()
        again = input("Play again? (yes / no): ").strip().lower()
        if again not in ("yes", "y"):
            print("\nGoodbye! 👋")
            break

if __name__ == "__main__":
    main()