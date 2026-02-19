import pygame
import time
import random
import mediapipe as mp # Import necessário para desenhar landmarks se disponível
from pygame import Rect

from src.config import *
from src.assets import ASSET_PATHS, load_gif_frames, safe_load, split_sheet_horizontal
from src.sprites import Ollie, Obstacle
from src.utils import HandDetector

class Game:
    def __init__(self):
        pygame.init()
        try:
            pygame.mixer.init()
        except Exception:
            pass
        
        # Configuração da Janela (Redimensionável)
        self.logical_width = WIDTH
        self.logical_height = HEIGHT
        self.screen_width = WIDTH
        self.screen_height = HEIGHT
        
        self.screen = pygame.display.set_mode((self.screen_width, self.screen_height), pygame.RESIZABLE)
        self.logical_screen = pygame.Surface((self.logical_width, self.logical_height))
        
        pygame.display.set_caption("OLLIE'S ADVENTURE")
        self.clock = pygame.time.Clock()
        
        # Inicialização das fontes
        PIXEL_FONT_PATH = None 
        self.pixel_font = pygame.font.Font(PIXEL_FONT_PATH, PIXEL_FONT_SIZE) 
        self.big_pixel_font = pygame.font.Font(PIXEL_FONT_PATH, BIG_FONT_SIZE) 
        self.bigger_pixel_font = pygame.font.Font(PIXEL_FONT_PATH, BIGGER_FONT_SIZE) 
        
        self.font = self.pixel_font
        self.bigfont = self.big_pixel_font
        self.bigger_font = self.bigger_pixel_font
        self.story_font = pygame.font.Font(PIXEL_FONT_PATH, STORY_FONT_SIZE) 
        self.small_font = self.pixel_font
        
        # Carregamento Assets
        self.bg1 = safe_load(ASSET_PATHS.get("bg_1", ""))
        self.bg2 = safe_load(ASSET_PATHS.get("bg_2", ""))
        self.bg3 = safe_load(ASSET_PATHS.get("bg_3", ""))
        self.ground_img = safe_load(ASSET_PATHS.get("ground", ""))

        # Setup dos backgrounds e chão
        self._setup_backgrounds()

        # Carrega e escala frames do GIF (Menu)
        self.gif_frames = load_gif_frames(ASSET_PATHS.get("press_start_gif"))
        self.gif_idx = 0
        self.gif_timer = 0.0

        # Carrega Player e Obstáculos
        self._setup_sprites()
        
        # Variáveis de Jogo
        self.bg_offsets = [0.0, 0.0, 0.0]
        self.bg_speeds = [20.0, 40.0, 80.0]
        self.ground_x = 0.0
        self.ground_speed_factor = 1.0

        self.obstacles = pygame.sprite.Group() 
        self.coins_group = pygame.sprite.Group() 

        # Estado
        self.spawn_interval = SPAWN_INTERVAL_START
        self.spawn_timer = 0.0
        self.score = 0.0
        self.coins = 0 
        self.hand_open_count = 0  # 🆕 Contador de mãos abertas
        self.was_hand_open = False # Para detecção de borda da mão
        
        self.speed = 280.0 
        self.menu = True
        self.story_mode = False
        self.arriving = False 
        
        self.story_timer = 7.1 # 🆕 Aumentado de 5s para 7s
        
        self.game_over = False
        self.victory = False
        self.start_time = time.time()
        self.final_time = 0.0

        # Input
        self.hand = HandDetector()
        self.cam_surface = None
        self.last_landmarks = None
        
        # UI Rects (Lógicos)
        self.btn_restart_rect = None
        self.btn_menu_rect = None
        self.btn_menu_start_rect = None 
        
        # Áudio
        self._setup_audio()
        
        # Mouse
        self.mouse_pos_logical = (0,0)

    def _setup_backgrounds(self):
        try:
            bg1_ratio = self.bg1.get_width() / self.bg1.get_height()
            self.bg1_s = pygame.transform.scale(self.bg1, (int(self.logical_height * bg1_ratio), self.logical_height))
            bg2_ratio = self.bg2.get_width() / self.bg2.get_height()
            self.bg2_s = pygame.transform.scale(self.bg2, (int(self.logical_height * bg2_ratio), self.logical_height))
            bg3_ratio = self.bg3.get_width() / self.bg3.get_height()
            self.bg3_s = pygame.transform.scale(self.bg3, (int(self.logical_height * bg3_ratio), self.logical_height))
        except Exception:
            self.bg1_s = pygame.Surface((self.logical_width, self.logical_height)); self.bg1_s.fill((100,100,255)) 
            self.bg2_s = pygame.Surface((self.logical_width, self.logical_height)); self.bg2_s.fill((150,150,255)) 
            self.bg3_s = pygame.Surface((self.logical_width, self.logical_height)); self.bg3_s.fill((200,200,255)) 

        try:
            gw, gh = self.ground_img.get_width(), self.ground_img.get_height()
            self.ground_img = pygame.transform.scale(self.ground_img, (self.logical_width, int(gh * (self.logical_width / gw)))) 
            if self.ground_img.get_height() < self.logical_height * 0.15: 
                self.ground_img = pygame.transform.scale(self.ground_img, (self.logical_width, int(self.logical_height * 0.15)))
        except Exception:
            self.ground_img = pygame.Surface((self.logical_width, int(self.logical_height * 0.20)), pygame.SRCALPHA)
            self.ground_img.fill((100, 70, 40)) 

        ground_top_y = self.logical_height - self.ground_img.get_height()
        self.GROUND_Y = ground_top_y + (self.ground_img.get_height() * 0.2) 
        
        if self.GROUND_Y < self.logical_height * 0.7:
             self.GROUND_Y = self.logical_height * 0.8 
             
        self.house_img = safe_load(ASSET_PATHS.get("house_image", ""), fallback_size=(HOUSE_WIDTH, HOUSE_HEIGHT), fallback_color=BROWN)
        self.house_img = pygame.transform.scale(self.house_img, (HOUSE_WIDTH, HOUSE_HEIGHT))
        self.house_rect = self.house_img.get_rect(midbottom=(self.logical_width + 500, int(self.GROUND_Y)))

    def _setup_sprites(self):
        run_sheet = safe_load(ASSET_PATHS.get("cat_run_sheet", ""))
        run_frames = split_sheet_horizontal(run_sheet, RUN_FRAMES)
        jump_sheet = safe_load(ASSET_PATHS.get("cat_jump_sheet", ""))
        jump_frames = split_sheet_horizontal(jump_sheet, JUMP_FRAMES)

        self.player_run_frames = [pygame.transform.scale(f, (int(f.get_width()*PLAYER_SCALE), int(f.get_height()*PLAYER_SCALE))) for f in run_frames]
        self.player_jump_frames = [pygame.transform.scale(f, (int(f.get_width()*PLAYER_SCALE), int(f.get_height()*PLAYER_SCALE))) for f in jump_frames]
        
        self.player = Ollie(self.player_run_frames, self.player_jump_frames, self.GROUND_Y)
        self.player_group = pygame.sprite.GroupSingle(self.player)

        # Assets Obstáculos
        stone_ground_raw = safe_load(ASSET_PATHS.get("stone_block_ground", ""), fallback_size=STONE_BLOCK_SIZE, is_stone_ground=True)
        self.stone_block_ground_img = pygame.transform.scale(stone_ground_raw, STONE_BLOCK_SIZE)
        
        stone_air_raw = safe_load(ASSET_PATHS.get("stone_block_air", ""), fallback_size=STONE_BLOCK_SIZE, is_stone_air=True)
        self.stone_block_air_img = pygame.transform.scale(stone_air_raw, STONE_BLOCK_SIZE)

        self.coin_block_img = pygame.transform.scale(
            safe_load(ASSET_PATHS.get("coin_block", ""), fallback_size=COIN_BLOCK_SIZE, is_coin=True), COIN_BLOCK_SIZE
        )

        eye_sheet = safe_load(ASSET_PATHS.get("eye", ""), fallback_size=EYE_SIZE_BASE)
        eye_frames_raw = split_sheet_horizontal(eye_sheet, EYE_FRAMES)
        
        self.eye_frames_scaled = [
            pygame.transform.flip(
                pygame.transform.scale(f, (int(f.get_width() * EYE_SCALE_FACTOR), int(f.get_height() * EYE_SCALE_FACTOR))), 
                True, False
            ) 
            for f in eye_frames_raw
        ]

    def _setup_audio(self):
        self.coin_sound_fx = None
        try:
            coin_path = ASSET_PATHS.get("coin_sound")
            if coin_path and os.path.exists(coin_path):
                self.coin_sound_fx = pygame.mixer.Sound(coin_path)
        except Exception:
            pass
            
        try:
            if ASSET_PATHS.get("music") and os.path.exists(ASSET_PATHS["music"]):
                pygame.mixer.music.load(ASSET_PATHS["music"])
                pygame.mixer.music.play(-1)
        except Exception:
            pass

    def spawn_obstacle(self):
        if self.score >= HOUSE_SPAWN_SCORE: 
            return
            
        obstacle_type_choice = random.choices([0, 1, 2, 3], weights=[4, 3, 3, 1], k=1)[0]
        speed = self.speed + random.randint(20, 100)
        
        if obstacle_type_choice == 0: 
            obs = Obstacle(self.stone_block_ground_img, self.GROUND_Y, speed, is_flying=False)
            self.obstacles.add(obs)
        elif obstacle_type_choice == 1: 
            start_y = random.choice(STONE_AIR_HEIGHTS)
            obs = Obstacle(self.stone_block_air_img, start_y, speed, is_flying=True)
            self.obstacles.add(obs)
        elif obstacle_type_choice == 2: 
            start_y = random.choice(COIN_AIR_HEIGHTS)
            coin = Obstacle(self.coin_block_img, start_y, speed, is_flying=True, is_coin=True) 
            self.coins_group.add(coin)
        elif obstacle_type_choice == 3: 
            if self.eye_frames_scaled:
                start_y = random.choice(EYE_FLOAT_HEIGHTS)
                # 🆕 Colisão reduzida para o Eye (-0.4 em vez do padrão -0.2) para ser menos punitivo
                eye_obs = Obstacle(self.eye_frames_scaled, start_y, speed, is_animated=True, is_flying=True, collision_inflation=(-0.4, -0.4))
                self.obstacles.add(eye_obs)

    def update(self, dt):
        if self.menu or self.story_mode or self.game_over or self.victory:
            return

        if self.arriving: 
            # Lógica de chegada (cutscene final)
            self.obstacles.empty()
            self.coins_group.empty()
            
            target_house_x = self.logical_width // 2 + 150 
            target_player_x = self.logical_width // 2 - 200 
            
            if self.house_rect.centerx > target_house_x:
                house_move = (self.house_rect.centerx - target_house_x) * dt * 3 
                self.house_rect.x -= max(1, int(house_move))
            
            if self.player.rect.centerx < target_player_x:
                self.player.vx = 200 
            else:
                self.player.vx = 0.0 
            
            if self.house_rect.centerx <= target_house_x + 5 and self.player.rect.centerx >= target_player_x - 5:
                self.arriving = False
                self.victory = True
                self.final_time = time.time() - self.start_time
            
            self.player_group.update(dt)
            return

        # Game Loop Normal
        elapsed_min = (time.time() - self.start_time) / 60.0
        target = max(SPAWN_INTERVAL_MIN, SPAWN_INTERVAL_START - SPAWN_ACCEL_PER_MIN * elapsed_min)
        self.spawn_interval += (target - self.spawn_interval) * min(1.0, dt * 2.0)

        self.spawn_timer += dt
        if self.spawn_timer >= self.spawn_interval:
            self.spawn_obstacle()
            self.spawn_timer = 0.0

        self.player_group.update(dt)
        self.obstacles.update(dt) 
        self.coins_group.update(dt)

        self.score += self.speed * dt * 0.1
        self.speed = max(280.0, 280.0 + (self.score * 0.05)) 
        
        scroll_speed = self.speed * 1.0 

        # Parallax
        for i in range(3):
            bg_scroll_speed = self.speed * (self.bg_speeds[i] / self.bg_speeds[2])
            self.bg_offsets[i] -= bg_scroll_speed * dt
            
            if i == 0: sw = self.bg1_s.get_width()
            elif i == 1: sw = self.bg2_s.get_width()
            else: sw = self.bg3_s.get_width()
            
            if self.bg_offsets[i] <= -sw: 
                self.bg_offsets[i] += sw

        self.ground_x -= self.speed * self.ground_speed_factor * dt
        if self.ground_x <= -self.ground_img.get_width(): 
            self.ground_x += self.ground_img.get_width()
            
        self.house_rect.x -= int(scroll_speed * dt)
            
        # Colisão
        def custom_collide(sprite1, sprite2):
            return sprite1.collision_rect.colliderect(sprite2.collision_rect)
            
        if pygame.sprite.spritecollide(self.player, self.obstacles, False, collided=custom_collide):
            self.game_over = True
            self.final_time = time.time() - self.start_time

        collided_coins = pygame.sprite.spritecollide(self.player, self.coins_group, True, collided=custom_collide) 
        for coin in collided_coins:
            self.coins += 1 
            if self.coin_sound_fx:
                self.coin_sound_fx.play()

        if self.score >= VICTORY_SCORE and not self.arriving and not self.victory: 
            self.arriving = True
            self.final_time = time.time() - self.start_time
            if self.house_rect.right < self.logical_width:
                 self.house_rect.x = self.logical_width + 100 

    # --- INPUT ---
    def handle_input(self):
        # Mapeamento do mouse físico para lógico
        mouse_pos = pygame.mouse.get_pos()
        scale_x = self.logical_width / self.screen.get_width()
        scale_y = self.logical_height / self.screen.get_height()
        self.mouse_pos_logical = (int(mouse_pos[0] * scale_x), int(mouse_pos[1] * scale_y))

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.VIDEORESIZE:
                # Atualiza dimensão da janela física
                self.screen_width = event.w
                self.screen_height = event.h
                self.screen = pygame.display.set_mode((self.screen_width, self.screen_height), pygame.RESIZABLE)

            # --- INPUT POR ESTADO ---
            if self.menu:
                if event.type == pygame.MOUSEBUTTONDOWN:
                    if self.btn_menu_start_rect and self.btn_menu_start_rect.collidepoint(self.mouse_pos_logical):
                        self.menu = False
                        self.story_mode = True 
                        self.story_timer = 7.1 # Reset timer
                
            elif self.game_over:
                if event.type == pygame.MOUSEBUTTONDOWN:
                    if self.btn_restart_rect and self.btn_restart_rect.collidepoint(self.mouse_pos_logical):
                        self.reset_game()
                    elif self.btn_menu_rect and self.btn_menu_rect.collidepoint(self.mouse_pos_logical):
                        self.reset_game(to_menu=True)
            
            elif self.victory:
                 if event.type == pygame.MOUSEBUTTONDOWN:
                     if self.btn_menu_rect and self.btn_menu_rect.collidepoint(self.mouse_pos_logical):
                         self.reset_game(to_menu=True)

            elif self.story_mode:
                 if event.type == pygame.MOUSEBUTTONDOWN or (event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE):
                    self.story_mode = False
                    self.start_time = time.time()
                
            elif not self.arriving and not self.game_over and not self.victory: 
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_SPACE or event.key == pygame.K_UP:
                        # Pulo por teclado não incrementa "contador de mão", a menos que seja explicitamente solicitado (o pedido foi "vezes que abriu a mão")
                        self.player.jump()

    def handle_mediapipe_input(self, open_hand):
        if not self.menu and not self.game_over and not self.victory and not self.story_mode and not self.arriving:
            if open_hand:
                # Se a mão acabou de abrir (borda de subida) e o jogador pulou com sucesso
                if not self.was_hand_open: # Detecta transição
                    did_jump = self.player.jump()
                    # Incrementa count se abrir a mão (independente se pulou ou não? O user pediu "vezes que abriu a mão". Vamos contar detecções válidas de input)
                    self.hand_open_count += 1
            
            self.was_hand_open = open_hand

    def reset_game(self, to_menu=False):
        self.player.rect.midbottom = (150, int(self.GROUND_Y))
        self.player.vx = 0.0
        self.player.vy = 0.0
        self.player.on_ground = True
        self.player.state = "running"
        
        self.obstacles.empty()
        self.coins_group.empty()
        
        self.spawn_interval = SPAWN_INTERVAL_START
        self.spawn_timer = 0.0

        self.score = 0.0
        self.coins = 0 
        self.hand_open_count = 0
        self.speed = 280.0 
        self.game_over = False
        self.arriving = False
        self.victory = False
        self.house_rect = self.house_img.get_rect(midbottom=(self.logical_width + 500, int(self.GROUND_Y)))
        self.start_time = time.time()
        self.final_time = 0.0
        
        if to_menu:
            self.menu = True
            self.story_mode = False

    # --- DRAWING ---
    def draw_background_layers(self, target_surf):
        bg_layers = [(self.bg1_s, self.bg_offsets[0]), 
                     (self.bg2_s, self.bg_offsets[1]), 
                     (self.bg3_s, self.bg_offsets[2])]
        for surface, offset in bg_layers:
            sw = surface.get_width()
            num_tiles = (self.logical_width // sw) + 2 
            for i in range(num_tiles):
                target_surf.blit(surface, (offset + i * sw, 0))

    def draw_player_and_obstacles(self, target_surf):
        if self.score >= HOUSE_SPAWN_SCORE or self.arriving or self.victory:
            target_surf.blit(self.house_img, self.house_rect)
        self.obstacles.draw(target_surf)
        self.coins_group.draw(target_surf) 
        self.player_group.draw(target_surf)
        
    def draw_ground_layer(self, target_surf):
        gx = int(self.ground_x)
        ground_top_y = self.logical_height - self.ground_img.get_height()
        gw = self.ground_img.get_width()
        # Desenha 2 tiles para cobrir scroll
        target_surf.blit(self.ground_img, (gx, ground_top_y))
        target_surf.blit(self.ground_img, (gx + gw, ground_top_y))

    def draw_menu(self, dt):
        # 🆕 GIF mais rápido (intervalo 0.04s)
        if self.gif_frames:
            self.gif_timer += dt
            if self.gif_timer >= 0.04: # Acelerado de 0.08
                self.gif_timer -= 0.04
                self.gif_idx = (self.gif_idx + 1) % len(self.gif_frames)
            # Escala para tela lógica
            frame = pygame.transform.scale(self.gif_frames[self.gif_idx], (self.logical_width, self.logical_height))
            self.logical_screen.blit(frame, (0,0))
        else:
            self.logical_screen.fill(LILAC)
            
        title_ollies = self.bigger_font.render("OLLIE'S", True, LILAC) 
        title_adventure = self.bigger_font.render("ADVENTURE", True, DARKER_PINK)
        
        total_width = title_ollies.get_width() 
        ollies_x = self.logical_width // 2 - total_width // 2 - (self.logical_width * 0.22)
        ollies_y = int(self.logical_height * 0.20) 
        adventure_x = ollies_x + title_ollies.get_width() // 2 - title_adventure.get_width() // 2
        adventure_y = ollies_y + title_ollies.get_height() - 10 
        
        self.logical_screen.blit(title_ollies, (ollies_x, ollies_y))
        self.logical_screen.blit(title_adventure, (adventure_x, adventure_y))
        
        # Botão INICIAR
        btn_text = self.bigfont.render("INICIAR AVENTURA", True, WHITE)
        btn_w = btn_text.get_width() + BUTTON_PADDING_X 
        btn_h = btn_text.get_height() + 20
        btn_x = self.logical_width//2 - btn_w//2
        btn_y = self.logical_height - 100
        
        self.btn_menu_start_rect = Rect(btn_x, btn_y, btn_w, btn_h)
        
        # Hover Effect
        color = PINK
        if self.btn_menu_start_rect.collidepoint(self.mouse_pos_logical):
            color = HOVER_COLOR

        pygame.draw.rect(self.logical_screen, color, self.btn_menu_start_rect, border_radius=15)
        self.logical_screen.blit(btn_text, (self.btn_menu_start_rect.centerx - btn_text.get_width()//2, 
                                            self.btn_menu_start_rect.centery - btn_text.get_height()//2))

    def draw_story_screen(self, dt):
        # 1. Fundo Mint Green
        self.logical_screen.fill(MINT_GREEN)
        
        # 2. Main Card (Pink rounded)
        card_w, card_h = 1000, 600
        cx = self.logical_width // 2 - card_w // 2
        cy = self.logical_height // 2 - card_h // 2
        
        card_rect = Rect(cx, cy, card_w, card_h)
        pygame.draw.rect(self.logical_screen, CARD_PINK, card_rect, border_radius=30)
        pygame.draw.rect(self.logical_screen, CARD_BORDER, card_rect, 8, border_radius=30) # Borda
        
        # 3. Story Text Box (Top)
        # Compactado: altura reduzida de 140 para 120, margem superior reduzida
        story_box_w = 800
        story_box_h = 120
        sbx = self.logical_width // 2 - story_box_w // 2
        sby = cy + 30 # Reduzido de +40
        
        pygame.draw.rect(self.logical_screen, (150, 50, 150), (sbx, sby, story_box_w, story_box_h), 2) # Outline roxo
        
        story_lines = [
            "A OLLiE SE PERDEU DE SUA DONA E ESTÁ QUERENDO",
            "VOLTAR PARA CASA. AJUDE ELA A ENCONTRAR O",
            "CAMINHO DE VOLTA!"
        ]
        
        ty = sby + 20
        for line in story_lines:
            text = self.story_font.render(line, True, TEXT_PURPLE) 
            self.logical_screen.blit(text, (self.logical_width//2 - text.get_width()//2, ty))
            ty += text.get_height() + 5 # Espaçamento entre linhas reduzido

        # 4. Controls Section
        lbl_ctrl = self.bigfont.render("CONTROLES", True, CONTROL_YELLOW)
        lbl_y = sby + story_box_h + 10 # Reduzido de +15
        self.logical_screen.blit(lbl_ctrl, (self.logical_width//2 - lbl_ctrl.get_width()//2, lbl_y))
        
        # Colunas com espaçamento reduzido
        col_y_start = lbl_y + 50 # Reduzido de +60
        left_center_x = self.logical_width // 2 - 250
        right_center_x = self.logical_width // 2 + 250
        
        # TECLADO
        lbl_key = self.font.render("TECLADO", True, TEXT_PURPLE)
        self.logical_screen.blit(lbl_key, (left_center_x - lbl_key.get_width()//2, col_y_start))
        
        # Pill: PRESSIONE ESPAÇO
        pill_w, pill_h = 300, 50
        pill_rect = Rect(left_center_x - pill_w//2, col_y_start + 35, pill_w, pill_h) # Reduzido y
        pygame.draw.rect(self.logical_screen, PILL_BG, pill_rect, border_radius=25)
        txt_space = self.font.render("PRESSIONE ESPAÇO", True, CARD_BORDER) 
        self.logical_screen.blit(txt_space, (pill_rect.centerx - txt_space.get_width()//2, pill_rect.centery - txt_space.get_height()//2))

        # "OU"
        lbl_ou = self.bigfont.render("OU", True, TEXT_PURPLE)
        self.logical_screen.blit(lbl_ou, (self.logical_width//2 - lbl_ou.get_width()//2, col_y_start + 35))

        # CÂMERA
        lbl_cam = self.font.render("CÂMERA", True, TEXT_PURPLE)
        self.logical_screen.blit(lbl_cam, (right_center_x - lbl_cam.get_width()//2, col_y_start))
        
        # Pill 1
        pill_rect_cam1 = Rect(right_center_x - pill_w//2, col_y_start + 35, pill_w, pill_h)
        pygame.draw.rect(self.logical_screen, PILL_BG, pill_rect_cam1, border_radius=25)
        txt_hand1 = self.font.render("ABRA A MÃO PARA PULAR", True, CARD_BORDER)
        self.logical_screen.blit(txt_hand1, (pill_rect_cam1.centerx - txt_hand1.get_width()//2, pill_rect_cam1.centery - txt_hand1.get_height()//2))

        # Pill 2
        pill_rect_cam2 = Rect(right_center_x - pill_w//2, col_y_start + 95, pill_w, pill_h)
        pygame.draw.rect(self.logical_screen, PILL_BG, pill_rect_cam2, border_radius=25)
        txt_hand2 = self.font.render("FECHE A MÃO PARA CORRER", True, CARD_BORDER)
        self.logical_screen.blit(txt_hand2, (pill_rect_cam2.centerx - txt_hand2.get_width()//2, pill_rect_cam2.centery - txt_hand2.get_height()//2))

        # 5. Timer Section (Movido para dentro do Flow normal, não fixo absoluto no footer)
        # O Timer agora fica logo abaixo dos controles, e o texto de objetivo abaixo dele ou vice-versa.
        # Vamos manter o objetivo, depois o timer, mas subindo tudo.
        
        obj_y = col_y_start + 160 
        obj_text = self.font.render(f"ALCANCE O SCORE {VICTORY_SCORE} PARA CHEGAR A CASA DE OLLIE", True, TEXT_PURPLE)
        self.logical_screen.blit(obj_text, (self.logical_width//2 - obj_text.get_width()//2, obj_y))

        # Timer Box
        self.story_timer = max(0.0, self.story_timer - dt)
        timer_value = int(self.story_timer) + 1
        timer_text = self.bigger_font.render(str(timer_value), True, CARD_BORDER)
        
        t_box_size = 90 # 🆕 Reduzido de 100
        t_box_x = self.logical_width // 2 - t_box_size // 2
        t_box_y = obj_y + 30 
        
        # Verifica se cabe (Debug visual mental: y=315+160+30 = 505. box ate 595. Card vai ate 660. Sobra espaço!)
        
        pygame.draw.rect(self.logical_screen, PILL_BG, (t_box_x, t_box_y, t_box_size, t_box_size), border_radius=20)
        pygame.draw.rect(self.logical_screen, (255, 255, 255, 100), (t_box_x, t_box_y, t_box_size, t_box_size), 4, border_radius=20)
        
        self.logical_screen.blit(timer_text, (t_box_x + t_box_size//2 - timer_text.get_width()//2, 
                                              t_box_y + t_box_size//2 - timer_text.get_height()//2))

        if self.story_timer <= 0.0:
            self.story_mode = False
            self.start_time = time.time()

    def draw_gameover_box(self):
        box_w, box_h = 600, 400
        bx = self.logical_width//2 - box_w//2
        by = self.logical_height//2 - box_h//2
        
        overlay = pygame.Surface((box_w, box_h), pygame.SRCALPHA)
        overlay.fill((30, 20, 40, 230)) 
        pygame.draw.rect(overlay, PINK, overlay.get_rect(), 5, border_radius=15)
        
        title = self.bigfont.render("GAME OVER", True, PINK)
        msg1 = self.font.render(f"Você fez {int(self.score)} pontos em {int(self.final_time)}s.", True, WHITE)
        msg2 = self.font.render(f"Moedas Coletadas: {self.coins}", True, WHITE)
        # 🆕 Mostra Qtd Mãos na tela
        msg3 = self.font.render(f"Vezes que abriu a mão: {self.hand_open_count}", True, WHITE)
        
        overlay.blit(title, (box_w//2 - title.get_width()//2, 30))
        overlay.blit(msg1, (box_w//2 - msg1.get_width()//2, 100))
        overlay.blit(msg2, (box_w//2 - msg2.get_width()//2, 140))
        overlay.blit(msg3, (box_w//2 - msg3.get_width()//2, 180))
        
        btn_w, btn_h = 150, 40
        btn_restart_x = box_w//2 - btn_w - 10
        btn_y = box_h - btn_h - 30
        
        self.btn_restart_rect = Rect(btn_restart_x, btn_y, btn_w, btn_h)
        # Mapeia para pos real (para hover funcionar localmente se checasse box) - mas aqui usamos lógico
        # Hover Effect Restart
        r_rect_global = self.btn_restart_rect.move(bx, by)
        color_r = DARKER_PINK
        if r_rect_global.collidepoint(self.mouse_pos_logical):
             color_r = HOVER_COLOR
        
        pygame.draw.rect(overlay, color_r, self.btn_restart_rect, border_radius=10)
        
        res_txt = self.small_font.render("REINICIAR", True, WHITE)
        overlay.blit(res_txt, (self.btn_restart_rect.centerx - res_txt.get_width()//2, self.btn_restart_rect.centery - res_txt.get_height()//2))
        
        btn_menu_x = box_w//2 + 10
        self.btn_menu_rect = Rect(btn_menu_x, btn_y, btn_w, btn_h)
        
        # Hover Effect Menu
        m_rect_global = self.btn_menu_rect.move(bx, by)
        color_m = DARKER_PINK
        if m_rect_global.collidepoint(self.mouse_pos_logical):
            color_m = HOVER_COLOR
            
        pygame.draw.rect(overlay, color_m, self.btn_menu_rect, border_radius=10)
        
        men_txt = self.small_font.render("MENU", True, WHITE)
        overlay.blit(men_txt, (self.btn_menu_rect.centerx - men_txt.get_width()//2, self.btn_menu_rect.centery - men_txt.get_height()//2))
        
        # Move rects para coordenadas lógicas globais para o input handle
        self.btn_restart_rect.move_ip(bx, by)
        self.btn_menu_rect.move_ip(bx, by)
        
        self.logical_screen.blit(overlay, (bx, by))

    def draw_victory_box(self):
        box_w, box_h = 600, 400
        bx = self.logical_width//2 - box_w//2
        by = self.logical_height//2 - box_h//2
        
        overlay = pygame.Surface((box_w, box_h), pygame.SRCALPHA)
        overlay.fill((20, 60, 40, 230)) 
        pygame.draw.rect(overlay, LILAC, overlay.get_rect(), 5, border_radius=15)
        
        title = self.bigfont.render("VITÓRIA!", True, LILAC)
        msg1 = self.font.render("Ollie encontrou o caminho de casa!", True, WHITE)
        msg2 = self.font.render(f"Tempo Total: {int(self.final_time)}s", True, WHITE)
        msg3 = self.font.render(f"Moedas Coletadas: {self.coins}", True, WHITE)
        msg4 = self.font.render(f"Vezes que abriu a mão: {self.hand_open_count}", True, WHITE)
        
        overlay.blit(title, (box_w//2 - title.get_width()//2, 30))
        overlay.blit(msg1, (box_w//2 - msg1.get_width()//2, 90))
        overlay.blit(msg2, (box_w//2 - msg2.get_width()//2, 130))
        overlay.blit(msg3, (box_w//2 - msg3.get_width()//2, 170))
        overlay.blit(msg4, (box_w//2 - msg4.get_width()//2, 210))
        
        btn_w, btn_h = 200, 40
        btn_menu_x = box_w//2 - btn_w//2
        btn_y = box_h - btn_h - 30
        self.btn_menu_rect = Rect(btn_menu_x, btn_y, btn_w, btn_h)
        
        # Hover
        m_rect_global = self.btn_menu_rect.move(bx, by)
        color = PINK
        if m_rect_global.collidepoint(self.mouse_pos_logical):
            color = HOVER_COLOR

        pygame.draw.rect(overlay, color, self.btn_menu_rect, border_radius=10)
        txt = self.small_font.render("MENU PRINCIPAL", True, WHITE)
        overlay.blit(txt, (self.btn_menu_rect.centerx - txt.get_width()//2, self.btn_menu_rect.centery - txt.get_height()//2))
        
        self.btn_menu_rect.move_ip(bx, by)
        self.logical_screen.blit(overlay, (bx, by))

    def draw(self):
        # Renderiza tudo na "logical_screen" (1280x720)
        self.draw_background_layers(self.logical_screen)
        self.draw_ground_layer(self.logical_screen) 
        self.draw_player_and_obstacles(self.logical_screen) 

        # HUD Keypoints Câmera
        if self.cam_surface:
            cam_copy = self.cam_surface.copy()
            if self.last_landmarks is not None:
                try:
                    mp_hands = mp.solutions.hands
                    for conn in mp_hands.HAND_CONNECTIONS:
                        a, b = conn
                        la = self.last_landmarks.landmark[a]
                        lb = self.last_landmarks.landmark[b]
                        ax = int(la.x * CAM_W)
                        ay = int(la.y * CAM_H)
                        bx = int(lb.x * CAM_W)
                        by = int(lb.y * CAM_H)
                        pygame.draw.line(cam_copy, (0,255,0), (ax, ay), (bx, by), 2)
                    for lm in self.last_landmarks.landmark:
                        x = int(lm.x * CAM_W)
                        y = int(lm.y * CAM_H)
                        pygame.draw.circle(cam_copy, (255,200,80), (x, y), 3)
                except Exception:
                    pass 
            x = self.logical_width - CAM_W - 12
            y = 12
            pygame.draw.rect(self.logical_screen, BLACK, (x-2, y-2, CAM_W+4, CAM_H+4))
            self.logical_screen.blit(cam_copy, (x, y))

        # HUD Principal
        current_time = self.final_time if (self.game_over or self.victory) else (time.time() - self.start_time)
        score_time_text = self.font.render(f"Score: {int(self.score)} Tempo: {int(current_time)}s", True, WHITE)
        self.logical_screen.blit(score_time_text, (12, 12))
        
        # Coins
        coin_icon_x = 12 
        coin_icon_y = 12 + score_time_text.get_height() + 5
        coin_icon_size = 32 
        
        if self.coin_block_img:
             self.logical_screen.blit(self.coin_block_img, (coin_icon_x, coin_icon_y))
        else:
            pygame.draw.rect(self.logical_screen, (255, 223, 0), (coin_icon_x, coin_icon_y, coin_icon_size, coin_icon_size))
        
        coins_text = self.font.render(f" x {self.coins}", True, WHITE)
        self.logical_screen.blit(coins_text, (coin_icon_x + coin_icon_size + 5, coin_icon_y + coin_icon_size//2 - coins_text.get_height()//2))

        # Overlays
        if self.game_over:
            self.draw_gameover_box()
        if self.victory:
            self.draw_victory_box()

        # Scale final para a tela real
        pygame.transform.scale(self.logical_screen, (self.screen_width, self.screen_height), self.screen)
        pygame.display.flip()

    def run(self):
        self.running = True
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0
            
            self.handle_input()
            
            open_hand = False
            if self.hand.mode == "mediapipe" and not self.menu and not self.game_over and not self.victory:
                open_hand, self.cam_surface, self.last_landmarks = self.hand.get_state()
                self.handle_mediapipe_input(open_hand)
            
            if self.menu:
                # Renderiza menu na logical screen
                self.draw_menu(dt)
                # Escala pra tela real
                pygame.transform.scale(self.logical_screen, (self.screen_width, self.screen_height), self.screen)
                pygame.display.flip()
            elif self.story_mode:
                self.draw_story_screen(dt)
                pygame.transform.scale(self.logical_screen, (self.screen_width, self.screen_height), self.screen)
                pygame.display.flip()
            else:
                self.update(dt)
                self.draw()

        self.hand.release()
        pygame.quit()
