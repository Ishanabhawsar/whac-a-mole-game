import pygame
import random
import sys
import time
import math

# ──────────────────────────────────────────────
#  INIT
# ──────────────────────────────────────────────
pygame.init()
pygame.mixer.init()

SCREEN_W, SCREEN_H = 900, 650
screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
pygame.display.set_caption("🔨 Whac-A-Mole")

clock = pygame.time.Clock()
FPS = 60

GAME_DURATION = 30        # 30 seconds

# ──────────────────────────────────────────────
#  COLOURS
# ──────────────────────────────────────────────
WHITE       = (255, 255, 255)
BLACK       = (0,   0,   0)
YELLOW      = (255, 220,  50)
RED         = (220,  30,  30)
DARK_RED    = (140,   0,   0)
GREEN       = ( 30, 180,  30)
DARK_GREEN  = (  0, 100,   0)
ORANGE      = (255, 140,   0)
BROWN       = (101,  67,  33)
CREAM       = (255, 250, 220)
SHADOW      = (  0,   0,   0, 120)
HIT_FLASH   = (255, 255,   0, 180)
SCORE_BG    = ( 20,  20,  20, 200)

# ──────────────────────────────────────────────
#  LOAD & SCALE ASSETS
# ──────────────────────────────────────────────
def load_image(path, size=None, fallback_color=None, fallback_size=(80, 80)):
    try:
        img = pygame.image.load(path).convert_alpha()
        if size:
            img = pygame.transform.smoothscale(img, size)
        return img
    except FileNotFoundError:
        print(f"[WARNING] '{path}' not found – using placeholder.")
        surf = pygame.Surface(size or fallback_size, pygame.SRCALPHA)
        surf.fill(fallback_color or (200, 100, 50, 255))
        return surf

background_img  = load_image("background.png", (SCREEN_W, SCREEN_H), (100, 160, 60))
mole_img_orig   = load_image("mole.png",        (140, 140),           (101, 67, 33))
hammer_img_orig = load_image("hammer.png",      (130, 130),           (80, 50, 20))

MOLE_SIZES = [
    (50, 35), (75, 55), (100, 78), (115, 100),
    (128, 118), (140, 140)
]
mole_frames = [
    pygame.transform.smoothscale(mole_img_orig, s) for s in MOLE_SIZES
]

mole_hit_img = pygame.transform.smoothscale(mole_img_orig, (150, 95))

hammer_normal = pygame.transform.smoothscale(hammer_img_orig, (130, 130))
hammer_swing  = pygame.transform.rotate(hammer_normal, -45)

# ──────────────────────────────────────────────
#  HOLE POSITIONS
# ──────────────────────────────────────────────
HOLE_ROWS, HOLE_COLS = 3, 3
HOLE_W, HOLE_H = 120, 50
HOLE_MARGIN_X, HOLE_MARGIN_Y = 220, 170
HOLE_SPACING_X, HOLE_SPACING_Y = 230, 160

holes = []
for row in range(HOLE_ROWS):
    for col in range(HOLE_COLS):
        cx = HOLE_MARGIN_X + col * HOLE_SPACING_X
        cy = HOLE_MARGIN_Y + row * HOLE_SPACING_Y
        holes.append(pygame.Rect(cx - HOLE_W // 2, cy - HOLE_H // 2, HOLE_W, HOLE_H))

NUM_HOLES = len(holes)

# ──────────────────────────────────────────────
#  FONTS
# ──────────────────────────────────────────────
try:
    font_big   = pygame.font.SysFont("comicsansms", 52, bold=True)
    font_med   = pygame.font.SysFont("comicsansms", 32, bold=True)
    font_small = pygame.font.SysFont("comicsansms", 22, bold=True)
    font_tiny  = pygame.font.SysFont("comicsansms", 16)
except:
    font_big   = pygame.font.SysFont(None, 52)
    font_med   = pygame.font.SysFont(None, 32)
    font_small = pygame.font.SysFont(None, 22)
    font_tiny  = pygame.font.SysFont(None, 16)

# ──────────────────────────────────────────────
#  HELPER – outlined text
# ──────────────────────────────────────────────
def draw_text_outlined(surf, text, font, color, outline_color, x, y, center=False):
    base    = font.render(text, True, color)
    outline = font.render(text, True, outline_color)
    ox, oy  = x, y
    if center:
        ox = x - base.get_width()  // 2
        oy = y - base.get_height() // 2
    for dx, dy in [(-2,0),(2,0),(0,-2),(0,2),(-2,-2),(2,-2),(-2,2),(2,2)]:
        surf.blit(outline, (ox + dx, oy + dy))
    surf.blit(base, (ox, oy))

# ──────────────────────────────────────────────
#  PARTICLE SYSTEM
# ──────────────────────────────────────────────
particles = []

def spawn_particles(x, y):
    for _ in range(18):
        angle = random.uniform(0, 2 * math.pi)
        speed = random.uniform(2, 7)
        color = random.choice([YELLOW, ORANGE, WHITE, (255, 100, 100)])
        size  = random.randint(4, 9)
        life  = random.randint(25, 45)
        particles.append({
            "x": x, "y": y,
            "vx": math.cos(angle) * speed,
            "vy": math.sin(angle) * speed,
            "color": color, "size": size,
            "life": life, "max_life": life
        })

def update_draw_particles(surf):
    dead = []
    for p in particles:
        p["x"] += p["vx"]
        p["y"] += p["vy"]
        p["vy"] += 0.25
        p["life"] -= 1
        alpha_ratio = p["life"] / p["max_life"]
        radius = max(1, int(p["size"] * alpha_ratio))
        color = (
            int(p["color"][0] * alpha_ratio),
            int(p["color"][1] * alpha_ratio),
            int(p["color"][2] * alpha_ratio),
        )
        pygame.draw.circle(surf, color, (int(p["x"]), int(p["y"])), radius)
        if p["life"] <= 0:
            dead.append(p)
    for p in dead:
        particles.remove(p)

# ──────────────────────────────────────────────
#  FLOATING SCORE TEXT
# ──────────────────────────────────────────────
score_texts = []

def spawn_score_text(x, y, pts=1):
    score_texts.append({"x": x, "y": y, "life": 55, "pts": pts})

def update_draw_score_texts(surf):
    dead = []
    for st in score_texts:
        st["y"]    -= 1.5
        st["life"] -= 1
        alpha = min(255, st["life"] * 5)
        txt = font_med.render(f"+{st['pts']}", True, YELLOW)
        txt.set_alpha(alpha)
        surf.blit(txt, (int(st["x"]) - txt.get_width() // 2, int(st["y"])))
        if st["life"] <= 0:
            dead.append(st)
    for st in dead:
        score_texts.remove(st)

# ──────────────────────────────────────────────
#  MOLE STATE MACHINE
# ──────────────────────────────────────────────
class Mole:
    RISE_FRAMES    = 12
    SINK_FRAMES    = 10
    HIT_FRAMES     = 20
    VISIBLE_TICKS  = 60

    def __init__(self, hole_index):
        self.hole_idx      = hole_index
        self.state         = "hidden"
        self.frame         = 0
        self.visible_timer = 0

    @property
    def hole_rect(self):
        return holes[self.hole_idx]

    def activate(self, speed_factor=1.0):
        self.state         = "rising"
        self.frame         = 0
        self.visible_timer = int(self.VISIBLE_TICKS / speed_factor)

    def whack(self):
        self.state = "hit"
        self.frame = 0

    def update(self):
        if self.state == "rising":
            self.frame += 1
            if self.frame >= self.RISE_FRAMES:
                self.state = "visible"
                self.frame = 0
        elif self.state == "visible":
            self.visible_timer -= 1
            if self.visible_timer <= 0:
                self.state = "sinking"
                self.frame = 0
        elif self.state == "sinking":
            self.frame += 1
            if self.frame >= self.SINK_FRAMES:
                self.state = "hidden"
                self.frame = 0
        elif self.state == "hit":
            self.frame += 1
            if self.frame >= self.HIT_FRAMES:
                self.state = "hidden"
                self.frame = 0

    def draw(self, surf):
        hole = self.hole_rect
        cx   = hole.centerx
        cy   = hole.centery

        if self.state == "hidden":
            return

        if self.state == "rising":
            t         = self.frame / self.RISE_FRAMES
            frame_idx = min(int(t * len(mole_frames)), len(mole_frames) - 1)
            img       = mole_frames[frame_idx]
            offset_y  = int((1 - t) * 40)
            img_rect  = img.get_rect(midbottom=(cx, cy + 10 - offset_y))
            surf.blit(img, img_rect)

        elif self.state == "visible":
            img      = mole_frames[-1]
            bob      = int(3 * math.sin(pygame.time.get_ticks() / 200))
            img_rect = img.get_rect(midbottom=(cx, cy + 10 + bob))
            surf.blit(img, img_rect)

        elif self.state == "sinking":
            t         = self.frame / self.SINK_FRAMES
            frame_idx = max(0, len(mole_frames) - 1 - int(t * len(mole_frames)))
            img       = mole_frames[frame_idx]
            offset_y  = int(t * 35)
            img_rect  = img.get_rect(midbottom=(cx, cy + 10 + offset_y))
            surf.blit(img, img_rect)

        elif self.state == "hit":
            t         = self.frame / self.HIT_FRAMES
            img       = mole_hit_img.copy()
            flash     = pygame.Surface(img.get_size(), pygame.SRCALPHA)
            flash_alpha = max(0, int(200 * (1 - t)))
            flash.fill((255, 50, 50, flash_alpha))
            img.blit(flash, (0, 0))
            img_rect  = img.get_rect(midbottom=(cx, cy + 22))
            surf.blit(img, img_rect)

    def hit_test(self, pos):
        if self.state not in ("visible", "rising"):
            return False
        hole     = self.hole_rect
        cx, cy   = hole.centerx, hole.centery - 30
        img      = mole_frames[-1]
        hit_rect = img.get_rect(center=(cx, cy))
        hit_rect.inflate_ip(10, 10)
        return hit_rect.collidepoint(pos)

# ──────────────────────────────────────────────
#  DRAW HOLE
# ──────────────────────────────────────────────
def draw_hole(surf, hole_rect):
    cx, cy = hole_rect.centerx, hole_rect.centery
    hw, hh = hole_rect.width // 2, hole_rect.height // 2

    pygame.draw.ellipse(surf, (30, 15, 5), hole_rect)
    inner = hole_rect.inflate(-10, -8)
    pygame.draw.ellipse(surf, (15, 5, 0), inner)
    rim_rect = pygame.Rect(cx - hw, cy - hh - 4, hw * 2, hh * 2)
    pygame.draw.arc(surf, BROWN, rim_rect, math.radians(20), math.radians(160), 5)

# ──────────────────────────────────────────────
#  HUD
# ──────────────────────────────────────────────
def draw_hud(surf, score, time_left):
    hud = pygame.Surface((SCREEN_W, 58), pygame.SRCALPHA)
    hud.fill((0, 0, 0, 165))
    surf.blit(hud, (0, 0))

    draw_text_outlined(surf, f"SCORE: {score}", font_med, YELLOW, DARK_RED, 18, 12)

    mins        = time_left // 60
    secs        = time_left % 60
    timer_color = RED if time_left <= 10 else (WHITE if time_left <= 30 else CREAM)
    draw_text_outlined(surf, f"{mins:02d}:{secs:02d}", font_med,
                       timer_color, DARK_RED, SCREEN_W // 2, 12)

    draw_text_outlined(surf, "HIT THE MOLE!", font_tiny, CREAM, BROWN,
                       SCREEN_W - 170, 20)

# ──────────────────────────────────────────────
#  SCREENS
# ──────────────────────────────────────────────
def draw_start_screen():
    screen.blit(background_img, (0, 0))
    overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 140))
    screen.blit(overlay, (0, 0))

    draw_text_outlined(screen, "WHAC-A-MOLE", font_big,
                       YELLOW, DARK_RED, SCREEN_W // 2, 170, center=True)
    draw_text_outlined(screen, "30-Second Challenge", font_small,
                       CREAM, BROWN, SCREEN_W // 2, 240, center=True)
    draw_text_outlined(screen, "Click on the moles to score points!",
                       font_small, WHITE, BLACK, SCREEN_W // 2, 310, center=True)

    pulse     = abs(math.sin(pygame.time.get_ticks() / 400))
    btn_color = (int(30 + 60 * pulse), int(160 + 60 * pulse), int(30 + 30 * pulse))
    btn_rect  = pygame.Rect(SCREEN_W // 2 - 130, 380, 260, 65)
    pygame.draw.rect(screen, btn_color, btn_rect, border_radius=14)
    pygame.draw.rect(screen, WHITE, btn_rect, 3, border_radius=14)
    draw_text_outlined(screen, "START GAME", font_med,
                       WHITE, DARK_GREEN, btn_rect.centerx, btn_rect.centery, center=True)

    draw_text_outlined(screen, "Moles appear for ~1 second each  |  Game lasts 30 secs",
                       font_tiny, CREAM, BLACK, SCREEN_W // 2, 480, center=True)

    pygame.display.flip()
    return btn_rect

def draw_game_over_screen(score):
    screen.blit(background_img, (0, 0))
    overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 160))
    screen.blit(overlay, (0, 0))

    draw_text_outlined(screen, "TIME'S UP!", font_big,
                       RED, DARK_RED, SCREEN_W // 2, 160, center=True)
    draw_text_outlined(screen, f"Your Score: {score}", font_big,
                       YELLOW, BROWN, SCREEN_W // 2, 250, center=True)

    if score >= 200:
        rating, color = "LEGENDARY!", YELLOW
    elif score >= 120:
        rating, color = "AMAZING!", ORANGE
    elif score >= 60:
        rating, color = "GREAT!", GREEN
    elif score >= 20:
        rating, color = "GOOD TRY!", CREAM
    else:
        rating, color = "KEEP PRACTICING!", WHITE

    draw_text_outlined(screen, rating, font_med,
                       color, BLACK, SCREEN_W // 2, 330, center=True)

    btn_rect = pygame.Rect(SCREEN_W // 2 - 130, 410, 260, 62)
    pygame.draw.rect(screen, GREEN, btn_rect, border_radius=14)
    pygame.draw.rect(screen, WHITE, btn_rect, 3, border_radius=14)
    draw_text_outlined(screen, "PLAY AGAIN", font_med,
                       WHITE, DARK_GREEN, btn_rect.centerx, btn_rect.centery, center=True)

    pygame.display.flip()
    return btn_rect

# ──────────────────────────────────────────────
#  GAME LOOP
# ──────────────────────────────────────────────
def run_game():
    pygame.mouse.set_visible(False)

    moles       = [Mole(i) for i in range(NUM_HOLES)]
    score       = 0
    start_ticks = pygame.time.get_ticks()

    next_mole_ticks = 0
    MIN_INTERVAL    = 70     # slowest minimum gap between spawns
    BASE_INTERVAL   = 130    # starting gap (frames)

    swinging       = False
    swing_timer    = 0
    SWING_DURATION = 12

    missed_flash = 0
    cursor_pos   = (0, 0)

    running = True
    while running:
        dt_ticks  = pygame.time.get_ticks()
        elapsed   = (dt_ticks - start_ticks) // 1000
        time_left = max(0, GAME_DURATION - elapsed)

        # Gentle ramp: only 40% faster by end of game
        speed_factor = 1.0 + (elapsed / GAME_DURATION) * 0.4

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.mouse.set_visible(True)
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.mouse.set_visible(True)
                    return 0

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                swinging    = True
                swing_timer = 0
                pos         = event.pos

                hit_any = False
                for mole in moles:
                    if mole.hit_test(pos):
                        mole.whack()
                        score += 1
                        spawn_particles(pos[0], pos[1])
                        spawn_score_text(pos[0], pos[1] - 20)
                        hit_any = True
                        break
                if not hit_any:
                    missed_flash = 8

            if event.type == pygame.MOUSEMOTION:
                cursor_pos = event.pos

        frame_count = pygame.time.get_ticks() // (1000 // FPS)
        if frame_count >= next_mole_ticks:
            hidden = [m for m in moles if m.state == "hidden"]
            if hidden:
                chosen = random.choice(hidden)
                chosen.activate(speed_factor)
            interval        = max(MIN_INTERVAL, int(BASE_INTERVAL / speed_factor))
            next_mole_ticks = frame_count + interval

        for mole in moles:
            mole.update()

        if swinging:
            swing_timer += 1
            if swing_timer >= SWING_DURATION:
                swinging = False

        if missed_flash > 0:
            missed_flash -= 1

        screen.blit(background_img, (0, 0))

        if missed_flash > 0:
            flash_surf = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
            flash_surf.fill((220, 0, 0, int(missed_flash / 8 * 80)))
            screen.blit(flash_surf, (0, 0))

        for hole in holes:
            draw_hole(screen, hole)

        for mole in sorted(moles, key=lambda m: m.hole_rect.centery):
            mole.draw(screen)

        update_draw_particles(screen)
        update_draw_score_texts(screen)

        draw_hud(screen, score, time_left)

        ham = hammer_swing if swinging else hammer_normal
        screen.blit(ham, (cursor_pos[0] - 10, cursor_pos[1] - 10))

        pygame.display.flip()
        clock.tick(FPS)

        if time_left <= 0:
            pygame.mouse.set_visible(True)
            return score

    pygame.mouse.set_visible(True)
    return score

# ──────────────────────────────────────────────
#  MAIN
# ──────────────────────────────────────────────
def main():
    pygame.mouse.set_visible(True)
    final_score = None

    while True:
        waiting = True
        while waiting:
            btn = draw_start_screen()
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit(); sys.exit()
                if event.type == pygame.MOUSEBUTTONDOWN:
                    if btn.collidepoint(event.pos):
                        waiting = False
            clock.tick(30)

        final_score = run_game()

        waiting = True
        while waiting:
            btn = draw_game_over_screen(final_score)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit(); sys.exit()
                if event.type == pygame.MOUSEBUTTONDOWN:
                    if btn.collidepoint(event.pos):
                        waiting = False
            clock.tick(30)

if __name__ == "__main__":
    main()