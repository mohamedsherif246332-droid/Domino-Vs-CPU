import pygame
import random
import sys

pygame.init()

# ── Constants ──────────────────────────────────────────────
W, H       = 1000, 700
TILE_W     = 54
TILE_H     = 100
PIP_R      = 6
FPS        = 60

# Colours
BG         = (34,  139, 34)   # green felt
TABLE_BG   = (22,  100, 22)
WHITE      = (255, 255, 255)
BLACK      = (10,  10,  10)
IVORY      = (255, 253, 240)
SELECTED   = (255, 215,   0)
PLAYABLE   = (100, 220, 100)
BTN_COL    = (50,  50,  50)
BTN_HOV    = (80,  80,  80)
BTN_TXT    = (255, 255, 255)
MSG_GOOD   = (50,  220, 50)
MSG_BAD    = (220, 50,  50)
MSG_NORM   = (240, 240, 240)
SHADOW     = (0,   0,   0,  80)

# Pip positions on a 3x3 grid (col, row) inside tile half
PIP_MAP = {
    0: [],
    1: [(1,1)],
    2: [(0,0),(2,2)],
    3: [(0,0),(1,1),(2,2)],
    4: [(0,0),(2,0),(0,2),(2,2)],
    5: [(0,0),(2,0),(1,1),(0,2),(2,2)],
    6: [(0,0),(2,0),(0,1),(2,1),(0,2),(2,2)],
}

font_lg = pygame.font.SysFont("segoeui", 26, bold=True)
font_md = pygame.font.SysFont("segoeui", 20)
font_sm = pygame.font.SysFont("segoeui", 16)

# ── Drawing helpers ────────────────────────────────────────

def draw_pip(surf, cx, cy):
    pygame.draw.circle(surf, BLACK, (cx, cy), PIP_R)

def draw_half(surf, x, y, w, h, n):
    """Draw pips for value n in a rectangle (x,y,w,h)."""
    pad = 10
    cell_w = (w - 2*pad) / 3
    cell_h = (h - 2*pad) / 3
    for (c, r) in PIP_MAP[n]:
        cx = int(x + pad + c * cell_w + cell_w / 2)
        cy = int(y + pad + r * cell_h + cell_h / 2)
        draw_pip(surf, cx, cy)

def draw_tile(surf, x, y, a, b, vertical=False,
              highlight=None, alpha=255):
    """Draw one domino tile. highlight = colour or None."""
    tw = TILE_W if not vertical else TILE_H
    th = TILE_H if not vertical else TILE_W

    # shadow
    shadow_surf = pygame.Surface((tw+4, th+4), pygame.SRCALPHA)
    shadow_surf.fill((0,0,0,0))
    pygame.draw.rect(shadow_surf, (0,0,0,60), (4,4,tw,th), border_radius=6)
    surf.blit(shadow_surf, (x-2, y-2))

    tile_surf = pygame.Surface((tw, th), pygame.SRCALPHA)
    tile_surf.fill((0,0,0,0))

    bg = IVORY
    pygame.draw.rect(tile_surf, bg, (0,0,tw,th), border_radius=6)
    if highlight:
        pygame.draw.rect(tile_surf, highlight, (0,0,tw,th),
                         width=3, border_radius=6)
    else:
        pygame.draw.rect(tile_surf, (180,170,150), (0,0,tw,th),
                         width=1, border_radius=6)

    if not vertical:
        # divider
        pygame.draw.line(tile_surf, (180,170,150),
                         (tw//2, 4), (tw//2, th-4), 1)
        draw_half(tile_surf, 0,      0, tw//2, th, a)
        draw_half(tile_surf, tw//2,  0, tw//2, th, b)
    else:
        pygame.draw.line(tile_surf, (180,170,150),
                         (4, th//2), (tw-4, th//2), 1)
        draw_half(tile_surf, 0, 0,      tw, th//2, a)
        draw_half(tile_surf, 0, th//2,  tw, th//2, b)

    if alpha < 255:
        tile_surf.set_alpha(alpha)
    surf.blit(tile_surf, (x, y))
    return pygame.Rect(x, y, tw, th)

def draw_button(surf, rect, label, hovered=False):
    col = BTN_HOV if hovered else BTN_COL
    pygame.draw.rect(surf, col, rect, border_radius=8)
    pygame.draw.rect(surf, (120,120,120), rect, width=1, border_radius=8)
    txt = font_sm.render(label, True, BTN_TXT)
    surf.blit(txt, txt.get_rect(center=rect.center))

# ── Game logic ─────────────────────────────────────────────

def make_deck():
    deck = [(i,j) for i in range(7) for j in range(i,7)]
    random.shuffle(deck)
    return deck

def can_play(d, bl, br, empty):
    if empty: return True
    return d[0] in (bl,br) or d[1] in (bl,br)

def place(d, board, bl, br, first):
    if first:
        board.append((d, False))
        return d[0], d[1]
    a,b = d
    if a == bl:   board.insert(0,(d,True));  return b, br
    elif b == bl: board.insert(0,(d,False)); return a, br
    elif b == br: board.append((d,False));   return bl, a
    elif a == br: board.append((d,True));    return bl, b

def cpu_pick(hand, bl, br, empty):
    opts = [(i,d) for i,d in enumerate(hand) if can_play(d,bl,br,empty)]
    if not opts: return -1
    return max(opts, key=lambda x: x[1][0]+x[1][1])[0]

def score(hand):
    return sum(d[0]+d[1] for d in hand)

# ── Main game class ────────────────────────────────────────

class DominoGame:
    def __init__(self):
        self.screen = pygame.display.set_mode((W, H))
        pygame.display.set_caption("Domino")
        self.clock = pygame.time.Clock()
        self.new_game()

    def new_game(self):
        deck = make_deck()
        self.player  = deck[:7]
        self.cpu     = deck[7:14]
        self.bone    = deck[14:]
        self.board   = []
        self.bl = self.br = None
        self.sel     = -1
        self.msg     = "Select a tile then click PLAY, or click DRAW"
        self.msg_col = MSG_NORM
        self.player_turn = True
        self.over    = False
        self.cpu_timer = 0

        # auto-open with highest double
        best, bidx = -1, -1
        for i,d in enumerate(self.player):
            if d[0]==d[1] and d[0]>best:
                best,bidx = d[0],i
        if bidx >= 0:
            d = self.player.pop(bidx)
            self.bl, self.br = place(d, self.board, None, None, True)
            self.msg = f"You open with [{d[0]}-{d[1]}]. Your turn!"
            self.msg_col = MSG_GOOD

    def set_msg(self, txt, col=MSG_NORM):
        self.msg, self.msg_col = txt, col

    def do_play(self, idx):
        d = self.player[idx]
        if not can_play(d, self.bl, self.br, len(self.board)==0):
            self.set_msg("That tile doesn't fit! Choose another or draw.", MSG_BAD)
            return
        self.player.pop(idx)
        self.bl, self.br = place(d, self.board, self.bl, self.br,
                                  len(self.board)==0)
        self.sel = -1
        if not self.player:
            self.set_msg("🎉  You win!  Press NEW GAME to play again.", MSG_GOOD)
            self.over = True
            return
        self.player_turn = False
        self.set_msg("CPU is thinking…")
        self.cpu_timer = pygame.time.get_ticks() + 900

    def do_draw(self):
        if not self.bone:
            self.set_msg("Boneyard is empty!", MSG_BAD)
            return
        d = self.bone.pop()
        self.player.append(d)
        self.sel = -1
        self.set_msg(f"Drew [{d[0]}-{d[1]}].", MSG_GOOD)

    def cpu_turn(self):
        idx = cpu_pick(self.cpu, self.bl, self.br, len(self.board)==0)
        if idx == -1:
            if self.bone:
                self.cpu.append(self.bone.pop())
                self.set_msg("CPU drew from boneyard. Your turn!")
            else:
                self.set_msg("CPU can't play. Your turn!")
                # check block
                if not any(can_play(d,self.bl,self.br,False) for d in self.player):
                    ps,cs = score(self.player), score(self.cpu)
                    if ps < cs:
                        self.set_msg(f"Game blocked! You win ({ps} vs {cs}).", MSG_GOOD)
                    elif cs < ps:
                        self.set_msg(f"Game blocked! CPU wins ({cs} vs {ps}).", MSG_BAD)
                    else:
                        self.set_msg(f"Game blocked! It's a tie ({ps}).", MSG_NORM)
                    self.over = True
                    return
        else:
            d = self.cpu.pop(idx)
            self.bl, self.br = place(d, self.board, self.bl, self.br,
                                      len(self.board)==0)
            self.set_msg(f"CPU played [{d[0]}-{d[1]}]. Your turn!")
            if not self.cpu:
                self.set_msg("🤖  CPU wins! Press NEW GAME.", MSG_BAD)
                self.over = True
                return
        self.player_turn = True

    # ── Layout ──────────────────────────────────────────────

    def board_tiles(self):
        """Return list of (surf_x, surf_y, a, b) for board tiles,
           centred in the board area."""
        if not self.board:
            return []
        items = []
        for d, flipped in self.board:
            a,b = (d[1],d[0]) if flipped else (d[0],d[1])
            items.append((a,b))

        # layout: horizontal row, wrap if needed
        board_area = pygame.Rect(20, 60, W-40, H-220)
        gap = 4
        tw = TILE_W + gap
        per_row = max(1, board_area.width // tw)
        rows = [items[i:i+per_row] for i in range(0, len(items), per_row)]
        total_h = len(rows) * (TILE_H + gap)
        start_y = board_area.y + (board_area.height - total_h) // 2

        result = []
        for ri, row in enumerate(rows):
            total_w = len(row) * tw - gap
            start_x = board_area.x + (board_area.width - total_w) // 2
            for ci, (a,b) in enumerate(row):
                x = start_x + ci * tw
                y = start_y + ri * (TILE_H + gap)
                result.append((x, y, a, b))
        return result

    def hand_rects(self):
        """Return list of pygame.Rect for each player tile."""
        n = len(self.player)
        if n == 0: return []
        gap = 8
        total = n * (TILE_W + gap) - gap
        start_x = (W - total) // 2
        y = H - TILE_H - 30
        return [pygame.Rect(start_x + i*(TILE_W+gap), y, TILE_W, TILE_H)
                for i in range(n)]

    # ── Render ──────────────────────────────────────────────

    def draw(self):
        s = self.screen
        s.fill(BG)

        # board area background
        pygame.draw.rect(s, TABLE_BG, (10, 50, W-20, H-230), border_radius=12)

        # board tiles
        for x,y,a,b in self.board_tiles():
            draw_tile(s, x, y, a, b)

        # board ends label
        if self.board:
            lbl = font_sm.render(
                f"Left: {self.bl}   Right: {self.br}   "
                f"Boneyard: {len(self.bone)}   CPU tiles: {len(self.cpu)}",
                True, (200,240,200))
            s.blit(lbl, (20, 20))

        # player hand
        rects = self.hand_rects()
        playable_set = {i for i,d in enumerate(self.player)
                        if can_play(d, self.bl, self.br, len(self.board)==0)}

        for i, (d, r) in enumerate(zip(self.player, rects)):
            hi = None
            if i == self.sel:
                hi = SELECTED
            elif i in playable_set and self.player_turn and not self.over:
                hi = PLAYABLE
            draw_tile(s, r.x, r.y, d[0], d[1], highlight=hi)

        # hand label
        hl = font_sm.render(f"Your hand  ({len(self.player)} tiles)", True, (220,220,220))
        s.blit(hl, (20, H - TILE_H - 55))

        # buttons
        btn_y = H - 52
        self.btn_play = pygame.Rect(W//2 - 190, btn_y, 120, 38)
        self.btn_draw = pygame.Rect(W//2 -  55, btn_y, 120, 38)
        self.btn_new  = pygame.Rect(W//2 +  80, btn_y, 120, 38)

        mx, my = pygame.mouse.get_pos()
        draw_button(s, self.btn_play, "PLAY",     self.btn_play.collidepoint(mx,my))
        draw_button(s, self.btn_draw, "DRAW",     self.btn_draw.collidepoint(mx,my))
        draw_button(s, self.btn_new,  "NEW GAME", self.btn_new.collidepoint(mx,my))

        # message
        msg_surf = font_md.render(self.msg, True, self.msg_col)
        s.blit(msg_surf, msg_surf.get_rect(centerx=W//2, y=H-90))

        pygame.display.flip()

    # ── Event loop ──────────────────────────────────────────

    def run(self):
        while True:
            self.clock.tick(FPS)
            now = pygame.time.get_ticks()

            # scheduled CPU move
            if (not self.player_turn and not self.over
                    and self.cpu_timer and now >= self.cpu_timer):
                self.cpu_timer = 0
                self.cpu_turn()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit(); sys.exit()

                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    mx, my = event.pos

                    # new game button always works
                    if self.btn_new.collidepoint(mx, my):
                        self.new_game()
                        continue

                    if self.over or not self.player_turn:
                        continue

                    # play button
                    if self.btn_play.collidepoint(mx, my):
                        if self.sel < 0:
                            self.set_msg("Select a tile first!", MSG_BAD)
                        else:
                            self.do_play(self.sel)
                        continue

                    # draw button
                    if self.btn_draw.collidepoint(mx, my):
                        self.do_draw()
                        continue

                    # click on hand tile
                    rects = self.hand_rects()
                    for i, r in enumerate(rects):
                        if r.collidepoint(mx, my):
                            self.sel = i if self.sel != i else -1
                            break

            self.draw()

if __name__ == "__main__":
    DominoGame().run()
