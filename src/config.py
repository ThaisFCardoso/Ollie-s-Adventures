import os
import sys

# ==============================================================================
# Constantes de Jogo e Cores
# ==============================================================================
WIDTH, HEIGHT = 1280, 720 
FPS = 60

LILAC = (36,216,92)
PINK = (255, 105, 180) 
WHITE = (255, 255, 255) 
BLACK = (0, 0, 0)
DARKER_PINK = (200, 50, 140) 
BROWN = (139, 69, 19) 
HOVER_COLOR = (255, 182, 193) 

# New Kawaii Palette
MINT_GREEN = (180, 255, 180)
CARD_PINK = (255, 105, 180)
CARD_BORDER = (255, 80, 150)
TEXT_PURPLE = (100, 0, 100)
CONTROL_YELLOW = (255, 255, 100)
PILL_BG = (255, 200, 220)
PILL_TEXT = (200, 50, 120)

# Physics & Scales
PLAYER_SCALE = 6 
OBSTACLE_SCALE_FACTOR = 1.0 
GRAVITY = 1800
JUMP_VELOCITY = -950 # Aumentado de -850 para pular mais alto

# Gameplay
SPAWN_INTERVAL_START = 1.6
SPAWN_INTERVAL_MIN = 0.45
SPAWN_ACCEL_PER_MIN = 0.035

CAM_W, CAM_H = 320, 240

RUN_FRAMES = 10
JUMP_FRAMES = 4
EYE_FRAMES = 8 

# Heights
STONE_AIR_HEIGHTS = [
    int(HEIGHT * 0.60), 
    int(HEIGHT * 0.45), 
]
COIN_AIR_HEIGHTS = [
    int(HEIGHT * 0.55), 
    int(HEIGHT * 0.40), 
]
EYE_FLOAT_HEIGHTS = [
    int(HEIGHT * 0.50), 
    int(HEIGHT * 0.35), 
]

# Sizes
STONE_BLOCK_SIZE = (96,96)
COIN_BLOCK_SIZE = (32,32) 
EYE_SIZE_BASE = (96,96) 
EYE_SCALE_FACTOR = 1.5 

HOUSE_WIDTH = 300  
HOUSE_HEIGHT = 225 

# Fonts
PIXEL_FONT_SIZE = 24 
BIG_FONT_SIZE = 36  
BIGGER_FONT_SIZE = 100 
STORY_FONT_SIZE = 28 

BUTTON_PADDING_X = 40 

# Score
VICTORY_SCORE = 3000
HOUSE_SPAWN_SCORE = VICTORY_SCORE - 300 
