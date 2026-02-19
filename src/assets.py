import os
import sys
import pygame
from pygame import Rect
from src.config import *

try:
    from PIL import Image
    def load_gif_frames(path):
        """Carrega frames de um arquivo GIF usando PIL."""
        if not path or not os.path.exists(path):
            return None
        try:
            im = Image.open(path)
            frames = []
            n = getattr(im, "n_frames", 1)
            for i in range(n):
                im.seek(i)
                rgb_im = im.convert("RGBA")
                size = rgb_im.size
                data = rgb_im.tobytes()
                surf = pygame.image.fromstring(data, size, "RGBA").convert_alpha()
                frames.append(surf)
            return frames
        except Exception as e:
            return None
except Exception:
    def load_gif_frames(path):
        return None

def resource_path(relative_path):
    """
    Obtém o caminho absoluto do recurso, compatível com PyInstaller.
    """
    try:
        base_path = sys._MEIPASS
    except Exception:
        # Assumindo que o script 'main.py' está na raiz do projeto (um nível acima de src)
        # Se este arquivo está em /src, então '..' leva para a raiz
        base_path = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

    return os.path.join(base_path, relative_path)

# ==============================================================================
# ⚠️ CAMINHOS DOS ASSETS
# ==============================================================================
# Note: Caminhos relativos baseados na raiz do projeto
ASSET_PATHS = {
    "press_start_gif": resource_path(r"assets\Press Start 2P.gif"),
    "music": resource_path(r"assets\platformer_level03_loop.ogg"),
    "cat_run_sheet": resource_path(r"assets\2_Cat_Run-Sheet.png"),
    "cat_jump_sheet": resource_path(r"assets\3_Cat_Jump-Sheet.png"),
    "bg_1": resource_path(r"assets\1.Backround.png"),
    "bg_2": resource_path(r"assets\2.Trees_back.png"),
    "bg_3": resource_path(r"assets\3.Trees_front.png"),
    "ground": resource_path(r"assets\4.Ground.png"),
    
    # NOVOS ASSETS PARA BLOCOS DE PEDRA
    "stone_block_ground": resource_path(r"assets\depositphotos_84083416-stock-illustration-texture-for-platformers-pixel-art.jpg"),
    "stone_block_air": resource_path(r"assets\parede-de-pedra-pavimento-de-tijolos-pedras-com-musgo-fundo-de-jogo-em-desenho-animado_191307-990.png"),
    
    "coin_block": resource_path(r"assets\image-removebg-preview (5).png"),
    "eye": resource_path(r"assets\Flight eye.png"),
    "house_image": resource_path(r"assets\atlas-props.png"), 
    "coin_sound": resource_path(r"assets\super-mario-coin-sound.mp3"),
}

def safe_load(path, fallback_size=(64,64), fallback_color=(200,200,200,255), is_coin=False, is_stone_ground=False, is_stone_air=False):
    """Carrega uma imagem com fallback para uma superfície colorida em caso de erro."""
    try:
        if not path or not os.path.exists(path):
            raise FileNotFoundError(path)
            
        img = pygame.image.load(path).convert_alpha()
        return img
    except Exception as e:
        # Debug/Fallback logic
        if is_stone_air:
             print(f"⚠️ ERRO AO CARREGAR ASSET AÉREO ({path}).")
            
        # Fallback para House
        if path and 'atlas-props.png' in path:
            fallback_color = BROWN 
            fallback_size = (HOUSE_WIDTH, HOUSE_HEIGHT)
            surf = pygame.Surface(fallback_size, pygame.SRCALPHA)
            surf.fill(fallback_color)
            pygame.draw.polygon(surf, (165,42,42), [(HOUSE_WIDTH//2, 0), (0, HOUSE_HEIGHT//3), (HOUSE_WIDTH, HOUSE_HEIGHT//3)])
            pygame.draw.rect(surf, BLACK, Rect(HOUSE_WIDTH//2 - 25, HOUSE_HEIGHT * 0.6, 50, HOUSE_HEIGHT * 0.4))
            return surf

        # Define cores de fallback
        if is_coin:
            fallback_color = (255, 223, 0, 255) 
        elif is_stone_ground:
            fallback_color = (150, 150, 150, 255) 
        elif is_stone_air:
            fallback_color = (100, 100, 100, 255) 
        
        surf = pygame.Surface(fallback_size, pygame.SRCALPHA)
        surf.fill(fallback_color)
        
        try:
            f = pygame.font.Font(None, 14)
            txt = f.render("missing", True, (60,60,60))
            surf.blit(txt, (4,4))
        except Exception:
            pass
        return surf

def split_sheet_horizontal(sheet, count):
    """Divide uma folha de sprites horizontalmente em frames."""
    try:
        sw, sh = sheet.get_size()
        if count <= 0 or sw <= 0 or sh <= 0:
            return [sheet]
        fw = sw // count
        frames = []
        for i in range(count):
            x = i * fw
            w = fw if i < count-1 else sw - x
            if w <= 0:
                continue
            frames.append(sheet.subsurface(Rect(x, 0, w, sh)).copy())
        if not frames:
            return [sheet]
        return frames
    except Exception as e:
        return [sheet]
