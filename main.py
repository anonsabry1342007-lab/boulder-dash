import random
import sys

import pygame

T = 40
COLS, ROWS = 16, 12
HUD = 40
W, H = COLS * T, ROWS * T + HUD

EMPTY, DIRT, ROCK, DIAMOND, WALL, EXIT = range(6)

pygame.init()
screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("Diamond Digger")
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 28)
big = pygame.font.SysFont(None, 64)


class Game:
    def __init__(self, level=1, score=0, lives=3):
        self.level, self.score, self.lives = level, score, lives
        self.over = False
        self.collected = 0
        self.inv = 0
        self.pr, self.pc = 1, 1
        self.move_cd = 0
        self.tick_t = 0
        self.sc_t = 0
        self.build()

    def build(self):
        g = [[WALL] * COLS for _ in range(ROWS)]
        for r in range(1, ROWS - 1):
            for c in range(1, COLS - 1):
                x = random.random()
                g[r][c] = (ROCK if x < 0.14 else DIAMOND if x < 0.24 else
                           EMPTY if x < 0.29 else DIRT)
        for r, c in [(1, 1), (1, 2), (2, 1), (1, 3)]:
            g[r][c] = EMPTY
        self.needed = 8 + 2 * self.level
        cells = [(r, c) for r in range(1, ROWS - 1) for c in range(1, COLS - 1) if g[r][c] == DIRT]
        have = sum(row.count(DIAMOND) for row in g)
        random.shuffle(cells)
        while have < self.needed + 3 and cells:
            r, c = cells.pop()
            g[r][c] = DIAMOND
            have += 1
        er, ec = random.randint(ROWS - 4, ROWS - 2), random.randint(COLS - 5, COLS - 2)
        g[er][ec] = EXIT
        self.g = g
        self.fall = [[False] * COLS for _ in range(ROWS)]
        self.scorp = []
        for _ in range(2 + self.level):
            while True:
                r, c = random.randint(2, ROWS - 2), random.randint(4, COLS - 3)
                if g[r][c] != EXIT and abs(r - 1) + abs(c - 1) > 8:
                    break
            for dc in (-1, 0, 1):
                if g[r][c + dc] in (DIRT, ROCK, DIAMOND):
                    g[r][c + dc] = EMPTY
            self.scorp.append([r, c, random.choice([(0, 1), (0, -1), (1, 0), (-1, 0)])])

    def scorpion_at(self, r, c):
        return next((s for s in self.scorp if s[0] == r and s[1] == c), None)

    def hurt(self):
        if self.inv > 0:
            return
        self.lives -= 1
        self.inv = 120
        self.pr, self.pc = 1, 1
        if self.lives <= 0:
            self.over = True

    def try_move(self, dr, dc):
        nr, nc = self.pr + dr, self.pc + dc
        t = self.g[nr][nc]
        if t == WALL:
            return
        if t in (EMPTY, DIRT):
            self.g[nr][nc] = EMPTY
        elif t == DIAMOND:
            self.g[nr][nc] = EMPTY
            self.collected += 1
            self.score += 50
        elif t == EXIT:
            if self.collected < self.needed:
                return
            self.__init__(self.level + 1, self.score + 500, self.lives)
            return
        elif t == ROCK and dr == 0:
            if self.g[nr][nc + dc] == EMPTY and not self.scorpion_at(nr, nc + dc):
                self.g[nr][nc + dc] = ROCK
                self.g[nr][nc] = EMPTY
                self.fall[nr][nc + dc] = False
            else:
                return
        else:
            return
        self.pr, self.pc = nr, nc

    def physics(self):
        g, fall = self.g, self.fall
        for r in range(ROWS - 2, -1, -1):
            for c in range(COLS):
                t = g[r][c]
                if t not in (ROCK, DIAMOND):
                    continue
                below = g[r + 1][c]
                if below == EMPTY:
                    if (self.pr, self.pc) == (r + 1, c):
                        if not fall[r][c]:
                            continue
                        self.hurt()
                    s = self.scorpion_at(r + 1, c)
                    if s:
                        if not fall[r][c]:
                            continue
                        self.scorp.remove(s)
                        self.score += 200
                    g[r + 1][c], g[r][c] = t, EMPTY
                    fall[r + 1][c], fall[r][c] = True, False
                elif below in (ROCK, DIAMOND):
                    for dc in (-1, 1):
                        if (g[r][c + dc] == EMPTY and g[r + 1][c + dc] == EMPTY
                                and not self.scorpion_at(r, c + dc)
                                and (self.pr, self.pc) not in ((r, c + dc), (r + 1, c + dc))):
                            g[r][c + dc], g[r][c] = t, EMPTY
                            fall[r][c] = False
                            break
                    else:
                        fall[r][c] = False
                else:
                    fall[r][c] = False

    def move_scorpions(self):
        for s in self.scorp:
            r, c, d = s
            if self.g[r + d[0]][c + d[1]] == EMPTY and random.random() > 0.15:
                s[0], s[1] = r + d[0], c + d[1]
            else:
                opts = [x for x in [(0, 1), (0, -1), (1, 0), (-1, 0)]
                        if self.g[r + x[0]][c + x[1]] == EMPTY]
                if opts:
                    s[2] = random.choice(opts)

    def update(self, keys):
        self.inv = max(0, self.inv - 1)
        self.move_cd = max(0, self.move_cd - 1)
        if not self.move_cd:
            for key, d in ((pygame.K_LEFT, (0, -1)), (pygame.K_a, (0, -1)), (pygame.K_RIGHT, (0, 1)),
                           (pygame.K_d, (0, 1)), (pygame.K_UP, (-1, 0)), (pygame.K_w, (-1, 0)),
                           (pygame.K_DOWN, (1, 0)), (pygame.K_s, (1, 0))):
                if keys[key]:
                    self.try_move(*d)
                    self.move_cd = 7
                    break
        self.tick_t += 1
        if self.tick_t >= 8:
            self.tick_t = 0
            self.physics()
        self.sc_t += 1
        if self.sc_t >= max(8, 18 - self.level):
            self.sc_t = 0
            self.move_scorpions()
        if self.inv == 0 and self.scorpion_at(self.pr, self.pc):
            self.hurt()

    # ---------- الرسم ----------
    def draw_tile(self, t, r, c):
        x, y = c * T, r * T + HUD
        cx, cy = x + T // 2, y + T // 2
        if t == DIRT:
            pygame.draw.rect(screen, (120, 78, 40), (x, y, T, T))
            for dx, dy in ((8, 10), (24, 6), (14, 26), (30, 28)):
                pygame.draw.circle(screen, (90, 55, 28), (x + dx, y + dy), 3)
        elif t == ROCK:
            pygame.draw.circle(screen, (130, 130, 140), (cx, cy), 17)
            pygame.draw.circle(screen, (170, 170, 180), (cx - 5, cy - 5), 6)
            pygame.draw.circle(screen, (80, 80, 90), (cx, cy), 17, 2)
        elif t == DIAMOND:
            pts = [(cx, y + 5), (x + 33, cy - 2), (cx, y + 35), (x + 7, cy - 2)]
            pygame.draw.polygon(screen, (90, 220, 255), pts)
            pygame.draw.polygon(screen, (230, 250, 255), [(cx, y + 5), (cx - 6, cy - 2), (cx, cy + 4)])
            pygame.draw.polygon(screen, (30, 120, 170), pts, 2)
        elif t == WALL:
            pygame.draw.rect(screen, (60, 60, 75), (x, y, T, T))
            pygame.draw.rect(screen, (35, 35, 48), (x, y, T, T), 2)
        elif t == EXIT:
            opened = self.collected >= self.needed
            col = (90, 230, 120) if opened and (pygame.time.get_ticks() // 250) % 2 else (200, 170, 60)
            pygame.draw.rect(screen, (40, 30, 20), (x + 4, y + 2, T - 8, T - 4), border_radius=8)
            pygame.draw.rect(screen, col if opened else (110, 110, 110), (x + 4, y + 2, T - 8, T - 4), 3, border_radius=8)

    def draw_scorpion(self, s):
        r, c, d = s
        cx, cy = c * T + T // 2, r * T + T // 2 + HUD
        body = (200, 70, 30)
        for dx in (-9, -3, 3, 9):
            pygame.draw.line(screen, (120, 40, 20), (cx + dx, cy), (cx + dx - 4, cy + 11), 2)
            pygame.draw.line(screen, (120, 40, 20), (cx + dx, cy), (cx + dx - 4, cy - 11), 2)
        pygame.draw.ellipse(screen, body, (cx - 12, cy - 7, 24, 14))
        pygame.draw.circle(screen, body, (cx + 12, cy), 6)
        pygame.draw.line(screen, body, (cx - 10, cy), (cx - 16, cy - 8), 4)       # الديل
        pygame.draw.line(screen, body, (cx - 16, cy - 8), (cx - 8, cy - 15), 4)
        pygame.draw.polygon(screen, (255, 230, 80), [(cx - 8, cy - 15), (cx - 3, cy - 12), (cx - 5, cy - 19)])
        pygame.draw.circle(screen, (240, 150, 90), (cx + 18, cy - 7), 4)           # كلاّبات
        pygame.draw.circle(screen, (240, 150, 90), (cx + 18, cy + 7), 4)
        pygame.draw.circle(screen, (255, 255, 255), (cx + 14, cy - 2), 2)

    def draw_player(self):
        if self.inv and (self.inv // 6) % 2:
            return
        cx, cy = self.pc * T + T // 2, self.pr * T + T // 2 + HUD
        pygame.draw.rect(screen, (60, 140, 230), (cx - 9, cy - 2, 18, 18), border_radius=4)
        pygame.draw.circle(screen, (255, 215, 180), (cx, cy - 6), 9)
        pygame.draw.ellipse(screen, (240, 190, 40), (cx - 11, cy - 17, 22, 12))      # خوذة
        pygame.draw.circle(screen, (255, 255, 200), (cx, cy - 15), 3)
        pygame.draw.circle(screen, (0, 0, 0), (cx - 3, cy - 6), 1)
        pygame.draw.circle(screen, (0, 0, 0), (cx + 3, cy - 6), 1)

    def draw(self):
        screen.fill((22, 14, 10))
        for r in range(ROWS):
            for c in range(COLS):
                self.draw_tile(self.g[r][c], r, c)
        for s in self.scorp:
            self.draw_scorpion(s)
        self.draw_player()
        pygame.draw.rect(screen, (15, 15, 25), (0, 0, W, HUD))
        txt = (f"Diamonds {self.collected}/{self.needed}    Lives {self.lives}"
               f"    Level {self.level}    Score {self.score}")
        screen.blit(font.render(txt, True, (255, 255, 255)), (10, 10))
        if self.over:
            t = big.render("GAME OVER", True, (255, 90, 90))
            s = font.render("Press R to restart", True, (255, 255, 255))
            screen.blit(t, t.get_rect(center=(W // 2, H // 2 - 20)))
            screen.blit(s, s.get_rect(center=(W // 2, H // 2 + 30)))


game = Game()
while True:
    for e in pygame.event.get():
        if e.type == pygame.QUIT:
            pygame.quit()
            sys.exit()
        if e.type == pygame.KEYDOWN and game.over and e.key == pygame.K_r:
            game = Game()
    if not game.over:
        game.update(pygame.key.get_pressed())
    game.draw()
    pygame.display.flip()
    clock.tick(60)
