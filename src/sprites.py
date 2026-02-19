import pygame
from src.config import *

class Ollie(pygame.sprite.Sprite):
    def __init__(self, run_frames, jump_frames, ground_y):
        super().__init__()
        # Inicialização segura dos frames
        if not run_frames:
            run_frames = [pygame.Surface((48,48))]
        if not jump_frames:
            jump_frames = [pygame.Surface((48,48))]
            
        self.run_frames = run_frames 
        self.jump_frames = jump_frames

        self.image = self.run_frames[0]
        self.rect = self.image.get_rect(midbottom=(150, int(ground_y))) 
        
        # Ajuste o retângulo de colisão para ser menor que o sprite
        self.collision_rect = self.rect.copy() 
        self.collision_rect.inflate_ip(-self.rect.width * 0.45, -self.rect.height * 0.35) 
        self.collision_rect.midbottom = self.rect.midbottom 

        self.vx = 0.0 
        self.vy = 0.0
        self.on_ground = True
        self.anim_timer = 0.0
        self.frame_index = 0
        self.state = "running"
        self.ground_y = int(ground_y)

    def update(self, dt):
        self.rect.x += int(self.vx * dt)
        
        if not self.on_ground:
            self.vy += GRAVITY * dt
            self.rect.y += int(self.vy * dt)
            if self.rect.bottom >= self.ground_y:
                self.rect.bottom = self.ground_y
                self.vy = 0.0
                self.on_ground = True
                self.state = "running"
            
        self.collision_rect.midbottom = self.rect.midbottom

        self.anim_timer += dt
        if self.state == "running" or self.vx != 0.0: 
            if self.anim_timer >= 0.07:
                self.anim_timer = 0.0
                self.frame_index = (self.frame_index + 1) % max(1, len(self.run_frames))
            self.image = self.run_frames[self.frame_index]
        else: 
            self.image = self.jump_frames[0]

    def jump(self):
        if self.on_ground:
            self.vy = JUMP_VELOCITY
            self.on_ground = False
            self.state = "jumping"
            self.frame_index = 0
            self.anim_timer = 0.0
            return True # Retorna True se pulou com sucesso
        return False

class Obstacle(pygame.sprite.Sprite):
    def __init__(self, frames, start_y, speed, is_animated=False, is_flying=False, is_coin=False, collision_inflation=(-0.20, -0.20)): 
        super().__init__()
        self.frames = frames if isinstance(frames, list) else [frames] 
        self.frame_index = 0.0
        self.image = self.frames[0]
        self.is_animated = is_animated
        self.is_flying = is_flying
        self.is_coin = is_coin 
        
        # Define a posição inicial fora da tela (usando uma largura lógica presumida se Width não estiver disponível, mas aqui importamos do config)
        self.rect = self.image.get_rect(midbottom=(WIDTH + 80, int(start_y))) 
        
        # Define o retângulo de colisão para o obstáculo
        self.collision_rect = self.rect.copy() 
        # Permite ajustar a "caixa de hit" individualmente
        inflate_w = self.rect.width * collision_inflation[0]
        inflate_h = self.rect.height * collision_inflation[1]
        self.collision_rect.inflate_ip(inflate_w, inflate_h)
        
        self.collision_rect.midbottom = self.rect.midbottom 

        self.speed = speed
        
    def update(self, dt):
        if self.is_animated:
            self.frame_index += 12 * dt 
            if self.frame_index >= len(self.frames):
                self.frame_index %= len(self.frames)
            self.image = self.frames[int(self.frame_index)]
        
        # Movimento horizontal
        self.rect.x -= int(self.speed * dt)
        
        self.collision_rect.midbottom = self.rect.midbottom
        
        # Mata o sprite se sair da tela logicamente
        if self.rect.right < -50:
            self.kill()
