import os
import time
import random
import winsound
import pygame

# Config
time_limit = 60
max_rounds = 6
win_score = 3

# Stock sound aliases (Windows)
SND_STARTUP  = "SystemAsterisk"
SND_ARM      = "SystemAsterisk"
SND_BUZZ     = "SystemHand"
SND_CORRECT  = "SystemExclamation"
SND_WRONG    = "SystemQuestion"
SND_TIMEUP   = "SystemExit"
SND_GENERIC  = "SystemDefault"

# Colors
BLACK = (10, 10, 12)
DARK = (20, 24, 28)
PANEL = (28, 34, 40)
ACCENT = (0, 160, 255)
GREEN = (60, 200, 120)
YELLOW = (230, 200, 80)
RED = (230, 80, 80)
WHITE = (235, 240, 245)
GRAY = (140, 150, 160)
BLUE = (100, 160, 255)
PINK = (255, 120, 150)

# State
armed = False
buzzed = None
timer_running = False
paused = False
remaining = time_limit

def play_alias(alias):
    try:
        winsound.PlaySound(alias, winsound.SND_ALIAS | winsound.SND_ASYNC)
    except Exception:
        pass

def timer_color(sec):
    if sec > 30: return GREEN
    if sec > 10: return YELLOW
    return RED

def draw_text(surface, text, font, color, pos, center=False):
    img = font.render(text, True, color)
    rect = img.get_rect()
    if center:
        rect.center = pos
    else:
        rect.topleft = pos
    surface.blit(img, rect)
    return rect

def draw_ui(screen, fonts, round_num, t1, t2, s1, s2, remaining, armed, buzzed, paused, match_info, scoreboard):
    screen.fill(BLACK)
    W, H = screen.get_size()
    header_h = 70
    footer_h = 70
    side_w = 300

    # Header
    pygame.draw.rect(screen, PANEL, (0, 0, W, header_h))
    draw_text(screen, "Bible Buzzer Tournament", fonts['h1'], WHITE, (20, 18))
    draw_text(screen, match_info, fonts['h3'], GRAY, (W - 20, 22))
    draw_text(screen, f"Round {round_num}/{max_rounds}", fonts['h3'], GRAY, (20, 45))

    # Footer controls
    pygame.draw.rect(screen, PANEL, (0, H - footer_h, W, footer_h))
    controls = f"[SPACE]=Arm  [A]={t1}  [L]={t2}  [ENTER]=Correct  [W]=Wrong  [R]=Reset  [ESC]=Exit"
    draw_text(screen, controls, fonts['mono'], WHITE, (W // 2, H - footer_h // 2), center=True)

    # Main panel
    main_rect = pygame.Rect(0, header_h, W - side_w, H - header_h - footer_h)
    pygame.draw.rect(screen, DARK, main_rect)

    # Sidebar (scoreboard)
    side_rect = pygame.Rect(W - side_w, header_h, side_w, H - header_h - footer_h)
    pygame.draw.rect(screen, DARK, side_rect)
    draw_text(screen, "Scoreboard", fonts['h2'], WHITE, (side_rect.x + 16, side_rect.y + 12))
    y = side_rect.y + 50
    for team, st in scoreboard.items():
        col = GREEN if st == "IN" else RED if st == "OUT" else YELLOW if st == "BYE" else ACCENT if st == "CHAMPION" else WHITE
        draw_text(screen, f"{team}", fonts['body'], WHITE, (side_rect.x + 16, y))
        draw_text(screen, f"{st}", fonts['body'], col, (side_rect.right - 80, y))
        y += 28
        if y > side_rect.bottom - 24:
            break

    # Timer/status
    tcol = timer_color(remaining)
    draw_text(screen, f"Timer: {remaining:02d}s", fonts['h1'], tcol, (main_rect.x + 24, main_rect.y + 18))
    status = f"{'ARMED' if armed else 'WAITING'}  |  {'PAUSED' if paused else 'RUNNING'}  |  Buzz: {buzzed or '—'}"
    draw_text(screen, status, fonts['body'], WHITE, (main_rect.x + 24, main_rect.y + 56))

    # Progress bar for timer
    bar_w = main_rect.width - 48
    bar_h = 16
    bar_x = main_rect.x + 24
    bar_y = main_rect.y + 84
    pygame.draw.rect(screen, PANEL, (bar_x, bar_y, bar_w, bar_h), border_radius=8)
    pct = max(0.0, min(1.0, remaining / time_limit))
    fill_w = int(bar_w * pct)
    pygame.draw.rect(screen, tcol, (bar_x, bar_y, fill_w, bar_h), border_radius=8)

    # Team panels
    box_w = (main_rect.width - 72) // 2
    box_h = main_rect.height - 140
    t1_rect = pygame.Rect(main_rect.x + 24, main_rect.y + 120, box_w, box_h)
    t2_rect = pygame.Rect(main_rect.x + 48 + box_w, main_rect.y + 120, box_w, box_h)
    pygame.draw.rect(screen, PANEL, t1_rect, border_radius=8)
    pygame.draw.rect(screen, PANEL, t2_rect, border_radius=8)
    pygame.draw.rect(screen, BLUE, t1_rect, width=2, border_radius=8)
    pygame.draw.rect(screen, PINK, t2_rect, width=2, border_radius=8)

    draw_text(screen, t1, fonts['h2'], BLUE, (t1_rect.x + 16, t1_rect.y + 12))
    draw_text(screen, t2, fonts['h2'], PINK, (t2_rect.x + 16, t2_rect.y + 12))
    draw_text(screen, f"{s1}", fonts['score'], WHITE, (t1_rect.right - 60, t1_rect.y + 12))
    draw_text(screen, f"{s2}", fonts['score'], WHITE, (t2_rect.right - 60, t2_rect.y + 12))

def get_team_names_with_window(screen, fonts):
    """Get team names while keeping the pygame window responsive"""
    clock = pygame.time.Clock()
    teams = []
    
    print("\n" + "="*50)
    print("ENTER TEAM NAMES IN THE TERMINAL")
    print("Enter team names (blank to finish). Need at least 2.")
    print("="*50 + "\n")
    
    i = 1
    while True:
        # Keep window responsive
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                raise SystemExit
        
        # Update display
        screen.fill(BLACK)
        draw_text(screen, "Bible Buzzer Tournament", fonts['h1'], ACCENT, (600, 200), center=True)
        draw_text(screen, "Enter team names in the TERMINAL/CONSOLE", fonts['h2'], WHITE, (600, 300), center=True)
        draw_text(screen, f"Teams entered so far: {len(teams)}", fonts['body'], GRAY, (600, 400), center=True)
        
        if teams:
            y = 450
            for t in teams:
                draw_text(screen, f"• {t}", fonts['body'], GREEN, (600, y), center=True)
                y += 30
        
        pygame.display.flip()
        clock.tick(30)
        
        # Non-blocking input check
        try:
            import msvcrt
            if msvcrt.kbhit():
                # There's input waiting, read it
                name = input(f"Team {i} name: ").strip()
                if not name:
                    if len(teams) >= 2:
                        break
                    print("You must enter at least two teams.")
                    continue
                teams.append(name)
                i += 1
        except:
            # Fallback to blocking input
            name = input(f"Team {i} name: ").strip()
            if not name:
                if len(teams) >= 2:
                    break
                print("You must enter at least two teams.")
                continue
            teams.append(name)
            i += 1
    
    return teams

def play_match(screen, fonts, t1, t2, match_info, scoreboard):
    global armed, buzzed, timer_running, paused, remaining
    s1 = 0
    s2 = 0
    clock = pygame.time.Clock()

    for round_num in range(1, max_rounds + 1):
        armed = False
        buzzed = None
        timer_running = False
        paused = False
        remaining = time_limit
        round_over = False

        # Wait for arm or false start
        while not armed:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    raise SystemExit
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        pygame.quit()
                        raise SystemExit
                    if event.key == pygame.K_SPACE:
                        play_alias(SND_ARM)
                        armed = True
                        timer_running = True
                        paused = False
                        timer_start = time.time()
                    elif event.key == pygame.K_a:
                        play_alias(SND_WRONG)
                        round_over = True
                        break
                    elif event.key == pygame.K_l:
                        play_alias(SND_WRONG)
                        round_over = True
                        break

            draw_ui(screen, fonts, round_num, t1, t2, s1, s2, remaining, armed, buzzed, paused, match_info, scoreboard)
            draw_text(screen, "Press SPACE to Arm", fonts['h2'], ACCENT, (screen.get_width()//2, 200), center=True)
            pygame.display.flip()
            clock.tick(60)

            if round_over:
                break

        if round_over:
            continue

        # Round loop
        attempted = set()

        while not round_over:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    raise SystemExit
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        pygame.quit()
                        raise SystemExit
                    if event.key == pygame.K_r:
                        play_alias(SND_GENERIC)
                        armed = False
                        buzzed = None
                        timer_running = False
                        paused = False
                        remaining = time_limit
                        break
                    if armed and not buzzed:
                        if event.key == pygame.K_a and t1 not in attempted:
                            buzzed = t1
                            paused = True
                            play_alias(SND_BUZZ)
                        if event.key == pygame.K_l and t2 not in attempted:
                            buzzed = t2
                            paused = True
                            play_alias(SND_BUZZ)
                    else:
                        if buzzed and event.key == pygame.K_RETURN:
                            play_alias(SND_CORRECT)
                            if buzzed == t1:
                                s1 += 1
                            else:
                                s2 += 1
                            round_over = True
                        if buzzed and event.key == pygame.K_w:
                            play_alias(SND_WRONG)
                            attempted.add(buzzed)
                            buzzed = None
                            paused = False

            # Timer
            if timer_running and not paused:
                new_remaining = max(0, time_limit - int(time.time() - timer_start))
                if new_remaining != remaining:
                    remaining = new_remaining
                if remaining == 0:
                    play_alias(SND_TIMEUP)
                    round_over = True

            draw_ui(screen, fonts, round_num, t1, t2, s1, s2, remaining, armed, buzzed, paused, match_info, scoreboard)
            pygame.display.flip()
            clock.tick(60)

            if not armed:
                break

        if s1 == win_score or s2 == win_score:
            break

    if s1 == win_score:
        return t1, t2
    if s2 == win_score:
        return t2, t1
    if s1 > s2: return t1, t2
    if s2 > s1: return t2, t1
    winner = random.choice([t1, t2])
    loser = t2 if winner == t1 else t1
    return winner, loser

def run_losers_bracket(screen, fonts, losers, round_label, scoreboard):
    rnd = 1
    pool = losers[:]
    while len(pool) > 1:
        random.shuffle(pool)
        next_pool = []
        if len(pool) % 2 == 1:
            bye_team = pool.pop()
            next_pool.append(bye_team)
            scoreboard[bye_team] = "IN"
        for i in range(0, len(pool), 2):
            t1, t2 = pool[i], pool[i+1]
            match_info = f"{round_label} - Losers Bracket R{rnd}"
            winner, loser = play_match(screen, fonts, t1, t2, match_info, scoreboard)
            next_pool.append(winner)
            scoreboard[winner] = "IN"
            scoreboard[loser] = "OUT"
        pool = next_pool
        rnd += 1
    return pool[0]

def run_tournament(screen, fonts, teams):
    rnd = 1
    current = teams[:]
    scoreboard = {t: "IN" for t in teams}

    while len(current) > 1:
        random.shuffle(current)
        next_round = []
        matches = []
        losers = []
        odd_team = None

        pool_size = len(current)

        if pool_size % 2 == 1:
            odd_team = current.pop()
            scoreboard[odd_team] = "BYE"

        for i in range(0, len(current), 2):
            matches.append((current[i], current[i+1]))

        for t1, t2 in matches:
            info = f"Tournament Round {rnd} - {pool_size} Teams"
            winner, loser = play_match(screen, fonts, t1, t2, info, scoreboard)
            next_round.append(winner)
            scoreboard[winner] = "IN"
            losers.append(loser)

        if odd_team:
            if pool_size >= 5 and len(losers) > 0:
                lb_winner = losers[0] if len(losers) == 1 else run_losers_bracket(screen, fonts, losers, f"Tournament Round {rnd}", scoreboard)
                final_info = f"Tournament Round {rnd} - Odd Team Challenge"
                final_winner, final_loser = play_match(screen, fonts, lb_winner, odd_team, final_info, scoreboard)
                next_round.append(final_winner)
                scoreboard[final_winner] = "IN"
                scoreboard[final_loser] = "OUT"
            elif len(losers) > 0:
                lb_winner = losers[0]
                final_info = f"Tournament Round {rnd} - Odd Team Challenge"
                final_winner, final_loser = play_match(screen, fonts, lb_winner, odd_team, final_info, scoreboard)
                next_round.append(final_winner)
                scoreboard[final_winner] = "IN"
                scoreboard[final_loser] = "OUT"
            else:
                next_round.append(odd_team)
                scoreboard[odd_team] = "IN"

        current = next_round
        rnd += 1

    champ = current[0]
    scoreboard[champ] = "CHAMPION"
    return champ, scoreboard

def win_screen(screen, fonts, winner, scoreboard):
    clock = pygame.time.Clock()
    play_alias(SND_GENERIC)
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); raise SystemExit
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                if event.key == pygame.K_RETURN:
                    play_alias(SND_GENERIC)
                    return True

        screen.fill(BLACK)
        W, H = screen.get_size()
        pygame.draw.rect(screen, PANEL, (0, 0, W, 90))
        draw_text(screen, "TOURNAMENT CHAMPION!", fonts['h1'], WHITE, (W//2, 20), center=True)
        draw_text(screen, f"🏆 {winner} 🏆", fonts['h1'], ACCENT, (W//2, 55), center=True)

        y = 110
        draw_text(screen, "Final Standings", fonts['h2'], WHITE, (20, y)); y += 40
        for team, st in scoreboard.items():
            col = (GREEN if st == "CHAMPION" else RED if st == "OUT" else YELLOW if st == "BYE" else WHITE)
            draw_text(screen, f"{team:20} {st}", fonts['body'], col, (40, y)); y += 28
            if y > H - 120: break

        draw_text(screen, "Press ENTER to play again or ESC to exit", fonts['body'], GRAY, (W//2, H - 50), center=True)
        pygame.display.flip()
        clock.tick(60)

def main():
    pygame.init()
    screen = pygame.display.set_mode((1200, 700), pygame.RESIZABLE)
    pygame.display.set_caption("Bible Buzzer Tournament")

    fonts = {
        'h1': pygame.font.SysFont("segoeui,arial", 34, bold=True),
        'h2': pygame.font.SysFont("segoeui,arial", 28, bold=True),
        'h3': pygame.font.SysFont("segoeui,arial", 20),
        'body': pygame.font.SysFont("segoeui,consolas,arial", 20),
        'mono': pygame.font.SysFont("consolas", 18),
        'score': pygame.font.SysFont("segoeui,arial", 32, bold=True),
    }

    # Get teams with responsive window
    teams = get_team_names_with_window(screen, fonts)
    
    play_alias(SND_STARTUP)

    while True:
        winner, board = run_tournament(screen, fonts, teams)
        again = win_screen(screen, fonts, winner, board)
        if not again:
            break

    pygame.quit()

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        input("Press Enter to exit...")