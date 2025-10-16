import pygame, random, time, os
import cv2
import mediapipe as mp

# ------------------- Pygame Setup -------------------
pygame.init()
WIDTH, HEIGHT = 600, 800
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Car game by developer Harsh Maheshwari")
clock = pygame.time.Clock()
FPS = 60

# Colors
ROAD_GRAY = (60, 60, 60)
WHITE = (255, 255, 255)  
YELLOW = (255, 200, 0)
BLUE = (0, 120, 255)
RED = (230, 30, 30)
GREEN = (0, 255, 0)
BLACK = (0, 0, 0)

# Player setup
player_w, player_h = 50, 100
player_x = WIDTH // 2 - player_w // 2
player_y = HEIGHT - player_h - 20
player_speed = 7

# Enemy setup
enemy_w, enemy_h = 50, 100
enemy_speed = 5
enemies = []

# Road lines
lane_lines = [i * 200 for i in range(1, 3)]
lane_y_positions = [y for y in range(0, HEIGHT, 120)]
lane_speed = 8

# Game variables
score = 0
game_speed = 80
game_over = False

# Shield system (unlimited, can toggle with hand)
shield_active = False

# Hearts / lives
lives = 5
max_lives = 5

# Fonts
font = pygame.font.SysFont(None, 36)
big_font = pygame.font.SysFont(None, 72)

# ---------------- High Score ----------------
highscore_file = "highscore.txt"
def load_high_score():
    if os.path.exists(highscore_file):
        with open(highscore_file, "r") as f:
            try:
                return int(f.read().strip())
            except:
                return 0
    return 0
def save_high_score(score):
    with open(highscore_file, "w") as f:
        f.write(str(score))
high_score = load_high_score()

# ---------------- FUNCTIONS ----------------
def draw_road():
    screen.fill(ROAD_GRAY)
    for x in lane_lines:
        for y in lane_y_positions:
            pygame.draw.rect(screen, WHITE, (x - 5, y, 10, 80))
    for i in range(len(lane_y_positions)):
        lane_y_positions[i] += lane_speed
        if lane_y_positions[i] > HEIGHT:
            lane_y_positions[i] = -80

def create_enemy():
    lane_positions = [100, 300, 500]
    x = random.choice(lane_positions) - enemy_w // 2
    y = -enemy_h
    return pygame.Rect(x, y, enemy_w, enemy_h)

def draw_car(x, y, color):
    pygame.draw.rect(screen, color, (x, y, player_w, player_h), border_radius=6)
    pygame.draw.rect(screen, WHITE, (x + 8, y + 12, player_w - 16, 28), border_radius=3)

def draw_shield(x, y):
    pygame.draw.circle(screen, (0, 200, 255), (x + player_w // 2, y + player_h // 2), 70, 4)

def draw_hearts():
    for i in range(lives):
        pygame.draw.circle(screen, RED, (20 + i * 35, 20), 12)

def display_text(text, size, color, y_offset=0):
    font_used = big_font if size == "big" else font
    txt = font_used.render(text, True, color)
    screen.blit(txt, (WIDTH // 2 - txt.get_width() // 2, HEIGHT // 2 + y_offset))

# ---------------- MediaPipe Setup ----------------
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7)
mp_draw = mp.solutions.drawing_utils
cap = cv2.VideoCapture(0)

# ---------------- Main Loop ----------------
running = True
last_speed_increase_time = time.time()

while running:
    clock.tick(FPS)
    ret, frame = cap.read()
    if not ret:
        break
    frame = cv2.flip(frame, 1)
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    result = hands.process(rgb_frame)

    hand_x = None
    shield_gesture = False
    hand_closed = False

    if result.multi_hand_landmarks:
        hand_landmarks = result.multi_hand_landmarks[0]
        hand_x = hand_landmarks.landmark[9].x
        
        # Detect shield activation: show 2 fingers
        tip_ids = [8, 12]  # Index and middle fingertips
        fingers_up = sum([hand_landmarks.landmark[id].y < hand_landmarks.landmark[id-2].y for id in tip_ids])
        if fingers_up >= 2:
            shield_active = True

        # Detect hand closed: all fingers below knuckles
        all_fingers = [8, 12, 16, 20]
        fingers_down = sum([hand_landmarks.landmark[id].y > hand_landmarks.landmark[id-2].y for id in all_fingers])
        if fingers_down == len(all_fingers):
            shield_active = False

    # Event Handling
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    keys = pygame.key.get_pressed()
    if keys[pygame.K_q]:
        running = False

    if not game_over:
        draw_road()

        # Hand controlled movement
        if hand_x is not None:
            player_x = int(hand_x * (WIDTH - player_w))
            player_x = max(0, min(player_x, WIDTH - player_w))

        # Enemy spawning
        if len(enemies) < 5:
            enemies.append(create_enemy())

        # Move enemies straight down
        for e in enemies[:]:
            e.y += enemy_speed
            if e.y > HEIGHT:
                enemies.remove(e)
                score += 1
                if score % 10 == 0:
                    enemy_speed += 1
                    game_speed += 5
                    lane_speed += 0.5

        # Update high score
        if score > high_score:
            high_score = score

        # Draw enemies
        for e in enemies:
            draw_car(e.x, e.y, RED)

        # Draw player
        draw_car(player_x, player_y, BLUE)

        # Draw shield if active
        if shield_active:
            draw_shield(player_x, player_y)

        # Collision detection (shield protects from game over)
        player_rect = pygame.Rect(player_x, player_y, player_w, player_h)
        for e in enemies[:]:
            if player_rect.colliderect(e):
                if shield_active:
                    enemies.remove(e)
                else:
                    enemies.remove(e)
                    lives -= 1
                    if lives <= 0:
                        game_over = True
                        save_high_score(high_score)

        # Speed increase over time
        if time.time() - last_speed_increase_time >= 10:
            game_speed += 2
            enemy_speed += 0.5
            last_speed_increase_time = time.time()

        # HUD
        score_text = font.render(f"Score: {score}", True, WHITE)
        speed_text = font.render(f"Speed: {int(game_speed)} km/h", True, YELLOW)
        high_score_text = font.render(f"High Score: {high_score}", True, GREEN)
        screen.blit(score_text, (10, 50))
        screen.blit(speed_text, (10, 80))
        screen.blit(high_score_text, (10, 110))
        shield_text = font.render("Shield: ACTIVE" if shield_active else "Shield: OFF", True, GREEN if shield_active else RED)
        screen.blit(shield_text, (10, 140))
        draw_hearts()

    else:
        screen.fill(WHITE)
        display_text("GAME OVER", "big", RED, -80)
        display_text(f"Your Score: {score}", "small", BLACK, -10)
        display_text(f"Highest Score: {high_score}", "small", GREEN, 40)
        display_text("Press R to Restart or Q to Quit", "small", BLACK, 90)

        if keys[pygame.K_r]:
            enemies.clear()
            player_x = WIDTH // 2 - player_w // 2
            enemy_speed = 5
            score = 0
            game_speed = 80
            lane_speed = 8
            shield_active = False
            lives = max_lives
            game_over = False

    pygame.display.update()

cap.release()
pygame.quit()
