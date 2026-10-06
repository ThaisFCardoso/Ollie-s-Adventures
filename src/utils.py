import cv2
import pygame
import mediapipe as mp
from src.config import CAM_W, CAM_H

class HandDetector:
    def __init__(self):
        self.mode = "keyboard"
        self.cap = None
        self.hands = None
        
        # Tenta importar CV2 e MediaPipe
        try:
            import cv2
            import mediapipe as mp
            self.has_cv = True
        except ImportError:
            self.has_cv = False
            self.mode = "keyboard"
            return

        if self.has_cv:
            try:
                # Tenta abrir câmera no índice 0 com backend padrão ou DirectShow no Windows
                backends = [cv2.CAP_ANY]
                if hasattr(cv2, "CAP_DSHOW"):
                    backends.append(cv2.CAP_DSHOW)

                for idx in [0, 1]:
                    for backend in backends:
                        self.cap = cv2.VideoCapture(idx, backend) if backend != cv2.CAP_ANY else cv2.VideoCapture(idx)
                        if self.cap.isOpened():
                            # Testa leitura de 1 frame
                            ret, _ = self.cap.read()
                            if ret:
                                break
                            self.cap.release()
                            self.cap = None
                        else:
                            self.cap.release()
                            self.cap = None
                    if self.cap and self.cap.isOpened():
                        break

                if self.cap and self.cap.isOpened():
                    self.hands = mp.solutions.hands.Hands(
                        static_image_mode=False,
                        max_num_hands=1,
                        min_detection_confidence=0.5,
                        min_tracking_confidence=0.5
                    )
                    self.mode = "mediapipe"
                    print("[HandDetector] Câmera conectada com sucesso! Controle por gestos da mão ativado.")
                else:
                    self.mode = "keyboard"
                    print("[HandDetector] Nenhuma câmera pôde ser aberta. Usando modo teclado (Espaço para pular).")
            except Exception as e:
                self.mode = "keyboard"
                print(f"[HandDetector] Erro ao inicializar MediaPipe/Câmera ({e}). Usando modo teclado.")
    
    def get_state(self):
        """Processa o frame da câmera para detectar o gesto de mão aberta."""
        if self.mode != "mediapipe" or not self.cap:
            return False, None, None
            
        ret, frame = self.cap.read()
        if not ret:
            return False, None, None
            
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        small = cv2.resize(rgb, (CAM_W, CAM_H))
        
        results = self.hands.process(small)
        open_hand = False
        landmarks = None
        
        if results.multi_hand_landmarks:
            landmarks = results.multi_hand_landmarks[0]
            tips = [8,12,16,20] # Pontas dos dedos (indicador, médio, anelar, mínimo)
            pips = [6,10,14,18] # Nós intermediários
            up = 0
            
            # Checa se a ponta do dedo está acima do nó intermediário (dedo estendido)
            # Nota: Em coordenadas de imagem, Y cresce para baixo, então Y_tip < Y_pip significa "acima"
            for t,p in zip(tips,pips):
                try:
                    if landmarks.landmark[t].y < landmarks.landmark[p].y:
                        up += 1
                except Exception:
                    pass
            
            # Condição para pular: 3 ou mais dedos estendidos
            if up >= 3:
                open_hand = True 
                
        # Converte o frame da câmera para uma superfície Pygame
        surf = pygame.image.frombuffer(small.tobytes(), small.shape[1::-1], "RGB").convert()
        return open_hand, surf, landmarks

    def release(self):
        """Libera a câmera ao sair."""
        try:
            if self.cap:
                self.cap.release()
        except Exception:
            pass
