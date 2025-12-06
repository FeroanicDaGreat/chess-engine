import pygame
import chess

# ---------- Config ----------
WIDTH, HEIGHT = 640, 680  # Extra height for status bar
BOARD_SIZE = 640
SQUARE_SIZE = BOARD_SIZE // 8
FPS = 60

# Colors
LIGHT = (240, 217, 181)
DARK = (181, 136, 99)
HIGHLIGHT = (246, 246, 105)
MOVE_HINT = (106, 162, 58)
SELECT = (186, 202, 68)
LAST_MOVE_COLOR = (80, 120, 220)
CHECK_HIGHLIGHT = (220, 50, 50)
TEXT_COLOR = (20, 20, 20)
DRAG_ALPHA = 180
PROMO_BG = (30, 30, 30)
PROMO_BORDER = (220, 220, 220)

# ---------- Init ----------
pygame.init()
WINDOW = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Chess — Drag & Drop, En Passant, Castling, Promotion")
CLOCK = pygame.time.Clock()
FONT = pygame.font.SysFont(None, 24)

# ---------- Load images ----------
# You said you use white: P.png,R.png,N.png,B.png,Q.png,K.png
# and black: P_b.png,R_b.png,N_b.png,B_b.png,Q_b.png,K_b.png
# Map them explicitly to python-chess symbols (upper = white, lower = black).
PIECE_FILE_BY_SYMBOL = {
    "P": "P.png", "R": "R.png", "N": "N.png", "B": "B.png", "Q": "Q.png", "K": "K.png",
    "p": "P_b.png", "r": "R_b.png", "n": "N_b.png", "b": "B_b.png", "q": "Q_b.png", "k": "K_b.png",
}

pieces_img = {}
for symbol, filename in PIECE_FILE_BY_SYMBOL.items():
    img = pygame.image.load(f"images/{filename}").convert_alpha()
    pieces_img[symbol] = pygame.transform.smoothscale(img, (SQUARE_SIZE, SQUARE_SIZE))

# ---------- Chess logic ----------
board = chess.Board()

# ---------- Helpers ----------
def square_to_rc(square):
    # python-chess: a1 = 0 at LSBit; we want rank 8 (top) at row 0
    row = 7 - (square // 8)
    col = square % 8
    return row, col

def rc_to_square(row, col):
    return (7 - row) * 8 + col

def mouse_to_square(pos):
    x, y = pos
    # Board area is BOARD_SIZE tall; status bar is below
    if y >= BOARD_SIZE:
        return None
    c = x // SQUARE_SIZE
    r = y // SQUARE_SIZE
    if 0 <= r < 8 and 0 <= c < 8:
        return rc_to_square(r, c)
    return None

def legal_targets_from(square):
    targets = set()
    for mv in board.legal_moves:
        if mv.from_square == square:
            targets.add(mv.to_square)
    return targets

# ---------- Drawing ----------
def draw_board(selected=None, legal_targets=None):
    # Squares
    for r in range(8):
        for c in range(8):
            color = LIGHT if (r + c) % 2 == 0 else DARK
            rect = pygame.Rect(c * SQUARE_SIZE, r * SQUARE_SIZE, SQUARE_SIZE, SQUARE_SIZE)
            pygame.draw.rect(WINDOW, color, rect)

            # selection highlight
            if selected is not None:
                sr, sc = square_to_rc(selected)
                if r == sr and c == sc:
                    pygame.draw.rect(WINDOW, SELECT, rect, 0)

            # legal move hints
            if legal_targets:
                sq = rc_to_square(r, c)
                if sq in legal_targets:
                    s = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE), pygame.SRCALPHA)
                    s.fill((MOVE_HINT[0], MOVE_HINT[1], MOVE_HINT[2], 80))
                    WINDOW.blit(s, rect.topleft)

    # Last move highlight
    if board.move_stack:
        mv = board.peek()
        for sq in [mv.from_square, mv.to_square]:
            r, c = square_to_rc(sq)
            rect = pygame.Rect(c * SQUARE_SIZE, r * SQUARE_SIZE, SQUARE_SIZE, SQUARE_SIZE)
            s = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE), pygame.SRCALPHA)
            s.fill((LAST_MOVE_COLOR[0], LAST_MOVE_COLOR[1], LAST_MOVE_COLOR[2], 60))
            WINDOW.blit(s, rect.topleft)

    # Check highlight on king
    if board.is_check():
        ks = board.king(board.turn)
        if ks is not None:
            r, c = square_to_rc(ks)
            rect = pygame.Rect(c * SQUARE_SIZE, r * SQUARE_SIZE, SQUARE_SIZE, SQUARE_SIZE)
            s = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE), pygame.SRCALPHA)
            s.fill((CHECK_HIGHLIGHT[0], CHECK_HIGHLIGHT[1], CHECK_HIGHLIGHT[2], 90))
            WINDOW.blit(s, rect.topleft)

def draw_pieces(skip_square=None, drag_pos=None, drag_symbol=None):
    # Regular pieces
    for sq in chess.SQUARES:
        if sq == skip_square:
            continue
        piece = board.piece_at(sq)
        if not piece:
            continue
        r, c = square_to_rc(sq)
        WINDOW.blit(pieces_img[piece.symbol()], (c * SQUARE_SIZE, r * SQUARE_SIZE))

    # Drag image
    if drag_pos and drag_symbol:
        img = pieces_img[drag_symbol].copy()
        img.set_alpha(DRAG_ALPHA)
        WINDOW.blit(img, (drag_pos[0] - SQUARE_SIZE // 2, drag_pos[1] - SQUARE_SIZE // 2))

def draw_status():
    # Status bar background
    pygame.draw.rect(WINDOW, (235, 235, 235), (0, BOARD_SIZE, WIDTH, HEIGHT - BOARD_SIZE))
    # Compose text
    if board.is_checkmate():
        # Side to move just got checkmated
        winner = "Black" if board.turn else "White"
        text = f"Checkmate — {winner} wins. Press R to reset."
    elif board.is_stalemate():
        text = "Stalemate — Draw. Press R to reset."
    elif board.is_insufficient_material():
        text = "Draw — Insufficient material. Press R to reset."
    elif board.is_seventyfive_moves():
        text = "Draw — 75-move rule. Press R to reset."
    elif board.is_fivefold_repetition():
        text = "Draw — Fivefold repetition. Press R to reset."
    else:
        side = "White" if board.turn else "Black"
        suffix = " (in check)" if board.is_check() else ""
        text = f"{side} to move{suffix}. LMB drag to move, RMB/Esc to cancel. R = reset"
    surf = FONT.render(text, True, TEXT_COLOR)
    WINDOW.blit(surf, (8, BOARD_SIZE + 8))

# ---------- Promotion UI ----------
PROMO_PIECES = [
    ("q", "Queen"),
    ("r", "Rook"),
    ("b", "Bishop"),
    ("n", "Knight"),
]

def show_promotion_menu(is_white, mouse_pos):
    item_size = SQUARE_SIZE
    padding = 8
    total_w = len(PROMO_PIECES) * item_size + (len(PROMO_PIECES)-1) * padding
    total_h = item_size
    x = max(0, min(mouse_pos[0] - total_w // 2, BOARD_SIZE - total_w))
    y = max(0, min(mouse_pos[1] - total_h // 2, BOARD_SIZE - total_h))

    rect = pygame.Rect(x-6, y-6, total_w+12, total_h+12)
    pygame.draw.rect(WINDOW, PROMO_BG, rect, 0, border_radius=8)
    pygame.draw.rect(WINDOW, PROMO_BORDER, rect, 2, border_radius=8)

    option_rects = []
    cur_x = x
    for key, _label in PROMO_PIECES:
        symbol = key.upper() if is_white else key.lower()
        r = pygame.Rect(cur_x, y, item_size, item_size)
        WINDOW.blit(pieces_img[symbol], r.topleft)
        option_rects.append((r, key))
        cur_x += item_size + padding

    pygame.display.flip()

    choosing = True
    chosen = None
    while choosing:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                raise SystemExit
            elif event.type == pygame.MOUSEBUTTONDOWN:
                mx, my = event.pos
                for r, key in option_rects:
                    if r.collidepoint(mx, my):
                        chosen = key
                        choosing = False
                        break
            elif event.type == pygame.KEYDOWN:
                if event.unicode.lower() in {"q","r","b","n"}:
                    chosen = event.unicode.lower()
                    choosing = False
        CLOCK.tick(FPS)
    return chosen  # 'q','r','b','n'

# ---------- Utility ----------
def is_game_over():
    return board.is_game_over()

def reset_game():
    board.reset()

# ---------- Main loop ----------
def main():
    running = True
    selected_square = None
    dragging_symbol = None
    dragging_from = None
    legal_targets = set()

    while running:
        CLOCK.tick(FPS)

        # Draw scene
        mouse_pos = pygame.mouse.get_pos()
        draw_board(selected_square, legal_targets)
        skip_sq = dragging_from if dragging_symbol else None
        draw_pieces(skip_sq, mouse_pos if dragging_symbol else None, dragging_symbol)
        draw_status()
        pygame.display.flip()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            # Reset
            if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                reset_game()
                selected_square = dragging_from = dragging_symbol = None
                legal_targets = set()
                continue

            # Allow cancel even after game over
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                selected_square = dragging_from = dragging_symbol = None
                legal_targets = set()
                continue
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
                selected_square = dragging_from = dragging_symbol = None
                legal_targets = set()
                continue

            # Block move inputs if game is over
            if is_game_over():
                continue

            # Start selection/drag
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                sq = mouse_to_square(event.pos)
                if sq is None:
                    continue
                piece = board.piece_at(sq)
                # Only allow dragging the side to move
                if piece and piece.color == board.turn:
                    selected_square = sq
                    dragging_from = sq
                    dragging_symbol = piece.symbol()
                    legal_targets = legal_targets_from(sq)
                else:
                    selected_square = dragging_from = dragging_symbol = None
                    legal_targets = set()

            # Drop / complete move
            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                if dragging_from is None:
                    continue
                target_sq = mouse_to_square(event.pos)
                if target_sq is None:
                    # drop off board cancels
                    selected_square = dragging_from = dragging_symbol = None
                    legal_targets = set()
                    continue

                # Determine if promotion is needed
                is_pawn = dragging_symbol.lower() == "p"
                to_rank = 7 - (target_sq // 8)  # UI row 0..7; promotion on row 0 or 7
                needs_promotion = is_pawn and (to_rank == 0 or to_rank == 7)

                move = chess.Move(dragging_from, target_sq)

                if needs_promotion:
                    # Ask promotion choice and set promotion piece type
                    is_white = dragging_symbol.isupper()
                    # Draw current frame before menu
                    draw_board(selected_square, legal_targets)
                    draw_pieces(dragging_from, event.pos, dragging_symbol)
                    draw_status()
                    pygame.display.flip()
                    choice = show_promotion_menu(is_white, event.pos)
                    promo_map = {"q": chess.QUEEN, "r": chess.ROOK, "b": chess.BISHOP, "n": chess.KNIGHT}
                    move = chess.Move(dragging_from, target_sq, promotion=promo_map[choice])

                # Validate and push (this covers normal moves, captures, en passant, and castling)
                if move in board.legal_moves:
                    board.push(move)

                # Reset drag state
                selected_square = dragging_from = dragging_symbol = None
                legal_targets = set()

    pygame.quit()

if __name__ == "__main__":
    main()
