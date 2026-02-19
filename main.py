import sys
import os

# Garante que o diretório atual e src estejam no path
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.append(current_dir)

from src.game import Game

if __name__ == '__main__':
    game = Game()
    game.run()