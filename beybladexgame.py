import pygame
import math
import random
import sys

pygame.init()
pygame.font.init()

# Ekran (Tam Ekran)
info = pygame.display.Info()
WIDTH, HEIGHT = info.current_w, info.current_h
screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.FULLSCREEN)
pygame.display.set_caption("BEYBLADE X: XONE - XS TEAM")
CLOCK = pygame.time.Clock()
FPS = 60

CX, CY = WIDTH // 2, HEIGHT // 2
ARENA_RADIUS = min(WIDTH, HEIGHT) // 2 - 70
RAIL_RADIUS = ARENA_RADIUS - 18

# Renkler
BG = (10, 12, 22)
ARENA_BG = (18, 24, 38)
WHITE = (248, 250, 252)
GRAY = (140, 150, 170)
CYAN = (56, 189, 248)
RED = (244, 63, 94)
YELLOW = (250, 204, 21)
GREEN = (52, 211, 153)
PURPLE = (192, 132, 252)
ORANGE = (251, 146, 60)

FONT = pygame.font.SysFont("Segoe UI", 20, bold=True)
BIG_FONT = pygame.font.SysFont("Segoe UI", 42, bold=True)
TITLE_FONT = pygame.font.SysFont("Segoe UI", 64, bold=True)

BEYBLADES = {
    "DranSword": {"color": CYAN, "atk": 1.35, "def": 0.9, "sta": 0.95, "spd": 1.25, "desc": "Attack | Yüksek Hız & Darbe"},
    "HellsScythe": {"color": RED, "atk": 1.15, "def": 1.0, "sta": 1.15, "spd": 1.1, "desc": "Balance | Dengeli & Seri"},
    "WizardArrow": {"color": YELLOW, "atk": 0.9, "def": 1.05, "sta": 1.4, "spd": 1.0, "desc": "Stamina | Uzun Dönüş"},
    "KnightShield": {"color": GREEN, "atk": 0.95, "def": 1.4, "sta": 1.1, "spd": 0.9, "desc": "Defense | Ağır & Sağlam"},
}

class Spark:
    def __init__(self, x, y, color, speed_mult=1.0):
        self.x, self.y = x, y
        ang = random.uniform(0, math.pi * 2)
        spd = random.uniform(3, 10) * speed_mult
        self.vx = math.cos(ang) * spd
        self.vy = math.sin(ang) * spd
        self.color = color
        self.life = random.randint(12, 24)
        self.max_life = self.life

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vx *= 0.92
        self.vy *= 0.92
        self.life -= 1

    def draw(self, surf, ox, oy):
        if self.life > 0:
            r = max(1, int(5 * (self.life / self.max_life)))
            pygame.draw.circle(surf, self.color, (int(self.x + ox), int(self.y + oy)), r)

class Beyblade:
    def __init__(self, name, x, y, is_player=True):
        stats = BEYBLADES[name]
        self.name = name
        self.color = stats["color"]
        self.atk = stats["atk"]
        self.defense = stats["def"]
        self.sta = stats["sta"]
        self.spd = stats["spd"]
        self.is_player = is_player

        self.x, self.y = x, y
        self.vx, self.vy = 0, 0
        self.radius = 24
        self.angle = 0
        self.rpm = 100.0
        self.max_rpm = 100.0
        self.dash_energy = 100.0
        self.is_dashing = False
        self.dash_timer = 0
        self.trail = []

    def apply_physics(self, keys, target):
        # Merkeze çekim (stadyum eğimi)
        dx = CX - self.x
        dy = CY - self.y
        dist = math.hypot(dx, dy) + 0.001
        pull = 0.22
        self.vx += (dx / dist) * pull
        self.vy += (dy / dist) * pull

        if self.is_player:
            ax, ay = 0, 0
            if keys[pygame.K_w] or keys[pygame.K_UP]: ay -= 1
            if keys[pygame.K_s] or keys[pygame.K_DOWN]: ay += 1
            if keys[pygame.K_a] or keys[pygame.K_LEFT]: ax -= 1
            if keys[pygame.K_d] or keys[pygame.K_RIGHT]: ax += 1
            mag = math.hypot(ax, ay)
            if mag > 0:
                self.vx += (ax / mag) * 0.45 * self.spd
                self.vy += (ay / mag) * 0.45 * self.spd

            # Xtreme Dash
            if keys[pygame.K_SPACE] and self.dash_energy >= 35 and self.dash_timer <= 0:
                tx, ty = target.x - self.x, target.y - self.y
                td = math.hypot(tx, ty) + 0.001
                boost = 17.5 * self.spd
                if dist > RAIL_RADIUS - 35:  # X-Line Ray bonusu!
                    boost *= 1.35
                self.vx = (tx / td) * boost
                self.vy = (ty / td) * boost
                self.dash_energy -= 45
                self.dash_timer = 24
                self.is_dashing = True
        else:
            # AI Mantığı
            tx, ty = target.x - self.x, target.y - self.y
            td = math.hypot(tx, ty) + 0.001
            self.vx += (tx / td) * 0.26 * self.spd
            self.vy += (ty / td) * 0.26 * self.spd
            if td > 140 and self.dash_energy >= 60 and random.random() < 0.02:
                boost = 15.0 * self.spd
                self.vx = (tx / td) * boost
                self.vy = (ty / td) * boost
                self.dash_energy -= 50
                self.dash_timer = 22
                self.is_dashing = True

        # Sürtünme ve hareket
        drag = 0.985 if self.dash_timer > 0 else 0.968
        self.vx *= drag
        self.vy *= drag
        self.x += self.vx
        self.y += self.vy

        # X-Line sekmesi (hafif geri tepme, aşırı hızda dışarı uçabilir)
        new_dist = math.hypot(self.x - CX, self.y - CY)
        if new_dist > ARENA_RADIUS - self.radius and new_dist < ARENA_RADIUS + 35:
            speed = math.hypot(self.vx, self.vy)
            if speed < 14.5:
                nx = (self.x - CX) / new_dist
                ny = (self.y - CY) / new_dist
                self.x = CX + nx * (ARENA_RADIUS - self.radius)
                self.y = CY + ny * (ARENA_RADIUS - self.radius)
                dot = self.vx * nx + self.vy * ny
                self.vx -= 1.65 * dot * nx
                self.vy -= 1.65 * dot * ny

        # Dönüş ve Enerji
        if self.dash_timer > 0:
            self.dash_timer -= 1
            self.is_dashing = True
        else:
            self.is_dashing = False

        self.dash_energy = min(100, self.dash_energy + 0.35)
        self.rpm = max(0, self.rpm - (0.045 / self.sta) - (0.03 if self.is_dashing else 0))
        self.angle += (self.rpm / 100.0) * (0.9 if self.is_dashing else 0.45)

        # İz (Trail)
        self.trail.append((self.x, self.y, self.is_dashing))
        if len(self.trail) > 14:
            self.trail.pop(0)

    def is_out(self):
        return math.hypot(self.x - CX, self.y - CY) > ARENA_RADIUS + 40

    def draw(self, surf, ox, oy):
        # İz çizimi
        for i, (tx, ty, dashing) in enumerate(self.trail):
            alpha_ratio = (i + 1) / len(self.trail)
            r = int(self.radius * alpha_ratio * (1.2 if dashing else 0.8))
            col = YELLOW if dashing else self.color
            pygame.draw.circle(surf, col, (int(tx + ox), int(ty + oy)), max(2, r), 2)

        px, py = int(self.x + ox), int(self.y + oy)
        # Dış bıçak katmanı
        for i in range(3):
            a = self.angle + i * (math.pi * 2 / 3)
            bx = px + math.cos(a) * (self.radius + 4)
            by = py + math.sin(a) * (self.radius + 4)
            pygame.draw.line(surf, WHITE if self.is_dashing else self.color, (px, py), (bx, by), 8)

        pygame.draw.circle(surf, (25, 30, 45), (px, py), self.radius - 2)
        pygame.draw.circle(surf, self.color, (px, py), self.radius - 2, 4)
        pygame.draw.circle(surf, YELLOW if self.is_dashing else WHITE, (px, py), 8)

# Oyun Durumları
state = "SELECT"  # SELECT, LAUNCH, BATTLE, ROUND_OVER, MATCH_OVER
player_choice = "DranSword"
enemy_choice = "HellsScythe"
player = None
enemy = None
p_score, e_score = 0, 0
sparks = []
shake = 0
launch_val = 0
launch_dir = 1
round_msg = ""
round_timer = 0
last_hit_by_player_dash = False

def start_round():
    global state, launch_val, launch_dir, player, enemy, sparks
    sparks.clear()
    player = Beyblade(player_choice, CX - 130, CY, True)
    enemy = Beyblade(enemy_choice, CX + 130, CY, False)
    launch_val = 0
    launch_dir = 1
    state = "LAUNCH"

def draw_arena(ox, oy):
    pygame.draw.circle(screen, (8, 10, 18), (CX + ox, CY + oy), ARENA_RADIUS + 28)
    pygame.draw.circle(screen, ARENA_BG, (CX + ox, CY + oy), ARENA_RADIUS)
    # X-Line Rayı
    pygame.draw.circle(screen, (30, 60, 95), (CX + ox, CY + oy), RAIL_RADIUS, 10)
    pygame.draw.circle(screen, CYAN, (CX + ox, CY + oy), RAIL_RADIUS, 2)
    pygame.draw.circle(screen, (35, 45, 70), (CX + ox, CY + oy), ARENA_RADIUS // 2, 2)
    pygame.draw.circle(screen, RED, (CX + ox, CY + oy), 12, 2)

def draw_bar(x, y, w, h, ratio, color, label):
    pygame.draw.rect(screen, (25, 32, 48), (x, y, w, h), border_radius=6)
    pygame.draw.rect(screen, color, (x, y, int(w * max(0, min(1, ratio))), h), border_radius=6)
    pygame.draw.rect(screen, WHITE, (x, y, w, h), 2, border_radius=6)
    screen.blit(FONT.render(label, True, WHITE), (x, y - 28))

names = list(BEYBLADES.keys())
running = True

while running:
    CLOCK.tick(FPS)
    keys = pygame.key.get_pressed()
    mx, my = pygame.mouse.get_pos()

    ox = random.randint(-shake, shake) if shake > 0 else 0
    oy = random.randint(-shake, shake) if shake > 0 else 0
    if shake > 0:
        shake -= 1

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False
            elif state == "SELECT":
                if event.key == pygame.K_RETURN:
                    enemy_choice = random.choice([n for n in names if n != player_choice])
                    p_score, e_score = 0, 0
                    start_round()
            elif state == "LAUNCH" and event.key == pygame.K_SPACE:
                # Zamanlama bonusu
                if 42 <= launch_val <= 58:
                    player.rpm = 120.0
                    player.max_rpm = 120.0
                    player.vx = 14
                    round_msg = "PERFECT SHOOT!"
                else:
                    player.rpm = 95.0
                    player.vx = 8
                    round_msg = "GO! SHOOT!"
                enemy.vx = -10
                enemy.vy = random.uniform(-6, 6)
                player.vy = random.uniform(-4, 4)
                state = "BATTLE"
            elif state == "ROUND_OVER" and event.key == pygame.K_SPACE:
                start_round()
            elif state == "MATCH_OVER" and event.key == pygame.K_SPACE:
                state = "SELECT"
        elif event.type == pygame.MOUSEBUTTONDOWN and state == "SELECT":
            start_x = CX - 420
            for i, n in enumerate(names):
                card = pygame.Rect(start_x + i * 215, CY - 90, 195, 190)
                if card.collidepoint(mx, my):
                    player_choice = n

    screen.fill(BG)

    if state == "SELECT":
        title = TITLE_FONT.render("BEYBLADE X: XONE", True, CYAN)
        screen.blit(title, title.get_rect(center=(CX, CY - 210)))
        sub = FONT.render("Beyblade'ini seç ve ENTER'a bas (Çıkış: ESC)", True, GRAY)
        screen.blit(sub, sub.get_rect(center=(CX, CY - 145)))

        start_x = CX - 420
        for i, n in enumerate(names):
            b = BEYBLADES[n]
            card = pygame.Rect(start_x + i * 215, CY - 90, 195, 190)
            selected = (n == player_choice)
            pygame.draw.rect(screen, (25, 33, 52), card, border_radius=14)
            pygame.draw.rect(screen, b["color"] if selected else GRAY, card, 4 if selected else 2, border_radius=14)
            pygame.draw.circle(screen, b["color"], (card.centerx, card.y + 62), 34, 6)
            pygame.draw.circle(screen, WHITE, (card.centerx, card.y + 62), 10)
            nt = FONT.render(n, True, WHITE)
            dt = FONT.render(b["desc"].split("|")[0], True, b["color"])
            screen.blit(nt, nt.get_rect(center=(card.centerx, card.y + 125)))
            screen.blit(dt, dt.get_rect(center=(card.centerx, card.y + 155)))

        btn = BIG_FONT.render("[ ENTER ] BAŞLA", True, YELLOW)
        screen.blit(btn, btn.get_rect(center=(CX, CY + 160)))

    elif state == "LAUNCH":
        draw_arena(0, 0)
        player.draw(screen, 0, 0)
        enemy.draw(screen, 0, 0)

        launch_val += 2.6 * launch_dir
        if launch_val >= 100 or launch_val <= 0:
            launch_dir *= -1

        txt = BIG_FONT.render("3 - 2 - 1  SPACE İLE FIRLAT!", True, YELLOW)
        screen.blit(txt, txt.get_rect(center=(CX, 110)))

        # Fırlatma Barı
        bw, bh = 420, 32
        bx, by = CX - bw // 2, HEIGHT - 120
        pygame.draw.rect(screen, (30, 38, 55), (bx, by, bw, bh), border_radius=10)
        pygame.draw.rect(screen, GREEN, (bx + int(bw * 0.42), by, int(bw * 0.16), bh), border_radius=4)
        cursor_x = bx + int(bw * (launch_val / 100))
        pygame.draw.rect(screen, WHITE, (cursor_x - 5, by - 6, 10, bh + 12), border_radius=3)

    elif state in ("BATTLE", "ROUND_OVER", "MATCH_OVER"):
        draw_arena(ox, oy)

        if state == "BATTLE":
            player.apply_physics(keys, enemy)
            enemy.apply_physics(keys, player)

            # Çarpışma
            dx = enemy.x - player.x
            dy = enemy.y - player.y
            dist = math.hypot(dx, dy)
            min_dist = player.radius + enemy.radius
            if dist < min_dist and dist > 0:
                nx, ny = dx / dist, dy / dist
                overlap = min_dist - dist
                player.x -= nx * overlap / 2
                player.y -= ny * overlap / 2
                enemy.x += nx * overlap / 2
                enemy.y += ny * overlap / 2

                rel_speed = math.hypot(player.vx - enemy.vx, player.vy - enemy.vy)
                power = max(5, rel_speed * 0.95)
                last_hit_by_player_dash = player.is_dashing

                player.vx -= nx * power * (enemy.atk / player.defense)
                player.vy -= ny * power * (enemy.atk / player.defense)
                enemy.vx += nx * power * (player.atk / enemy.defense)
                enemy.vy += ny * power * (player.atk / enemy.defense)

                player.rpm -= power * 0.55 / player.defense
                enemy.rpm -= power * (0.95 if player.is_dashing else 0.55) / enemy.defense

                shake = 10 if (player.is_dashing or enemy.is_dashing) else 5
                mx_c, my_c = (player.x + enemy.x) / 2, (player.y + enemy.y) / 2
                for _ in range(18 if player.is_dashing else 10):
                    sparks.append(Spark(mx_c, my_c, YELLOW if player.is_dashing else ORANGE, 1.4 if player.is_dashing else 1.0))

            # Kazanma Kontrolleri
            if enemy.is_out():
                pts = 3 if last_hit_by_player_dash else 2
                p_score += pts
                round_msg = f"{'XTREME FINISH! +3' if pts == 3 else 'OVER FINISH! +2'}"
                state = "MATCH_OVER" if p_score >= 4 else "ROUND_OVER"
            elif player.is_out():
                e_score += 2
                round_msg = "RAKİP: OVER FINISH! +2"
                state = "MATCH_OVER" if e_score >= 4 else "ROUND_OVER"
            elif enemy.rpm <= 0:
                p_score += 1
                round_msg = "SPIN FINISH! +1"
                state = "MATCH_OVER" if p_score >= 4 else "ROUND_OVER"
            elif player.rpm <= 0:
                e_score += 1
                round_msg = "RAKİP: SPIN FINISH! +1"
                state = "MATCH_OVER" if e_score >= 4 else "ROUND_OVER"

        for s in sparks[:]:
            s.update()
            s.draw(screen, ox, oy)
            if s.life <= 0:
                sparks.remove(s)

        player.draw(screen, ox, oy)
        enemy.draw(screen, ox, oy)

        # HUD
        draw_bar(40, 60, 260, 22, player.rpm / player.max_rpm, player.color, f"{player.name} (SEN)  RPM")
        draw_bar(40, 115, 260, 16, player.dash_energy / 100.0, YELLOW, "XTREME DASH (SPACE)")
        draw_bar(WIDTH - 300, 60, 260, 22, enemy.rpm / enemy.max_rpm, enemy.color, f"{enemy.name} (BOT)  RPM")

        score_txt = BIG_FONT.render(f"{p_score}  -  {e_score}", True, WHITE)
        screen.blit(score_txt, score_txt.get_rect(center=(CX, 50)))

        hint = FONT.render("WASD / Yön: Hareket  |  SPACE: Xtreme Dash  |  ESC: Çıkış", True, GRAY)
        screen.blit(hint, hint.get_rect(center=(CX, HEIGHT - 35)))

        if state == "ROUND_OVER":
            m = TITLE_FONT.render(round_msg, True, YELLOW)
            s = FONT.render("Sonraki raunt için SPACE'e bas", True, WHITE)
            screen.blit(m, m.get_rect(center=(CX, CY - 20)))
            screen.blit(s, s.get_rect(center=(CX, CY + 40)))
        elif state == "MATCH_OVER":
            win_txt = "KAZANDIN!" if p_score >= 4 else "KAYBETTİN!"
            m = TITLE_FONT.render(win_txt, True, GREEN if p_score >= 4 else RED)
            s = FONT.render("Tekrar oynamak için SPACE'e bas", True, WHITE)
            screen.blit(m, m.get_rect(center=(CX, CY - 20)))
            screen.blit(s, s.get_rect(center=(CX, CY + 40)))

    pygame.display.flip()

pygame.quit()
sys.exit()
