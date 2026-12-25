##
## CYBERSNAKE
## Snake as example for Alpha capabilities
## Gauthier Malfilatre
##

# FIXME: Remove for release
import os
os.environ["KANDINSKY_ZOOM_RATIO"] = '3'
os.environ["KANDINSKY_OS_MODE"] = '0'

import alpha
from kandinsky import fill_rect, draw_string
from ion import KEY_OK, KEY_LEFT, KEY_UP, KEY_DOWN, KEY_RIGHT, KEY_EXE, KEY_HOME
from time import monotonic
from random import randint

# NOTE: Constantes
SCREEN_WIDTH : int = 320
SCREEN_HEIGHT: int = 222

# NOTE: Directions
DIR_UP   : tuple[int, int] = ( 0, -1)
DIR_DOWN : tuple[int, int] = ( 0,  1)
DIR_LEFT : tuple[int, int] = (-1,  0)
DIR_RIGHT: tuple[int, int] = ( 1,  0)

# NOTE: Events definition
APPLE_EATEN          : str = "apple.eaten"
SCORE_SHOULD_INCREASE: str = "score.should_increase"
GAME_OVER            : str = "game.over"
RESET_DT             : str = "game.dt.reset"

# TODO: Palette from files :=)
COLOR_TITLE  : str = "#FDF500"
COLOR_BG     : str = "#1AC5B0"
COLOR_GAME_BG: str = "#710000"

class Apple:
    def __init__(self, bus: alpha.EventBus):
        self.__size: tuple[int, int]        = (10, 10)
        self.__pos : tuple[int, int] | None = None
        self.__respawn(None)

        # NOTE: Respawn apple when eaten
        bus.subscribe(self.__respawn, APPLE_EATEN)

    def pos(self) -> tuple[int, int]:
        """ Get pos """
        return self.__pos

    def __respawn(self, evt: alpha.Event):
        """ Respawn apple """
        self.__pos = (randint(0, (SCREEN_WIDTH // self.__size[0]) - 1), randint(0, (SCREEN_HEIGHT // self.__size[1]) - 1))

    def render(self):
        if (self.__size[0] is not None and self.__size[1] is not None):
            # fill_rect(self.__pos[0] * self.__size[0], self.__pos[1] * self.__size[1], *self.__size, "#CB1DCD")
            alpha.draw_sprite("apple", -3 + self.__pos[0] * self.__size[0], -3 + self.__pos[1] * self.__size[1])

class Snake:
    def __init__(self, bus: alpha.EventBus):
        self.__body: list[tuple[int]] = []
        self.__size: tuple[int]       = (10, 10)
        self.__acc : float            = 0
        self.__trig: float            = 0.2
        self.__dir : int              = DIR_UP

        self.__bus : alpha.EventBus   = bus

        for i in range(3):
            self.__body.append(
                (
                    SCREEN_WIDTH // (2 * self.__size[0]),
                    i + SCREEN_HEIGHT // (2 * self.__size[1])
                )
            )

        bus.subscribe(self.__grow, APPLE_EATEN)

    def pos(self) -> tuple[int]:
        """ Get pos """
        return self.__body[0]

    def __grow(self, *args):
        self.__body.append(self.__body[-1])
        # FIXME: yeah i know this is awful but idc
        self.__trig -= 0.01

    def update_dir(self, dir: tuple[int, int]) -> bool:
        if dir[1] == -self.__dir[1] or dir[0] == -self.__dir[0]: return
        self.__dir = dir

    def update(self, dt: float) -> bool:
        self.__acc += dt
        dirty: bool = False
        while self.__acc > self.__trig:
            dirty = True
            self.__acc -= self.__trig
            self.__body.pop()
            tmp = self.__body[0]
            self.__body.insert(0,
                (
                    tmp[0] + self.__dir[0],
                    tmp[1] + self.__dir[1]
                )
            )
            head = self.__body[0]
            if head in self.__body[1:] or not (0 <= head[0]*self.__size[0] < SCREEN_WIDTH) or not (0 <= head[1]*self.__size[1] < SCREEN_HEIGHT):
                self.__bus.dispatch(GAME_OVER)
        return dirty

    def render(self):
        # for p in self.__body:
        #     fill_rect(p[0] * self.__size[0], p[1] * self.__size[1], *self.__size, "#e455ae")
        alpha.draw_sprites([("snake_body", p[0] * self.__size[0] - 3, p[1] * self.__size[1] - 3) for p in self.__body[1:][::-1]])
        alpha.draw_sprite("snake_head", -3 + self.__body[0][0] * self.__size[0], self.__body[0][1] * self.__size[1] - 3)

class GameOver(alpha.Scene):
    def __init__(self):
        super().__init__()

    def update(self, app):
        """ Update de la scene actuelle, appelé à chaque itération de la boucle de jeu (dans App::run) """
        if app.keyboard.release(KEY_OK):
            app.scenes.change(TitleScreen(), app)
        elif app.keyboard.release(KEY_EXE):
            app.scenes.change(Game(), app)

    def render(self):
        """ Rendu de la scene actuelle, appelé à chaque itération de la boucle de jeu (dans App::run) """
        if not self.is_dirty(): return
        fill_rect(0, 0, 320, 222, COLOR_BG)
        draw_string("<G4M3 0V3R/>", (SCREEN_WIDTH - 12 * 10) // 2, 30, COLOR_TITLE, COLOR_BG)
        return super().render()

class ShouldExitGame(alpha.Scene):
    def update(self, app: alpha.App):
        """ Update de la scene actuelle, appelé à chaque itération de la boucle de jeu (dans App::run) """
        if app.keyboard.release(KEY_OK):
            app.scenes.change(TitleScreen(), app)
        elif app.keyboard.release(KEY_HOME):
            app.events.dispatch(RESET_DT)
            app.scenes.pop(app)

    def render(self):
        """ Rendu de la scene actuelle, appelé à chaque itération de la boucle de jeu (dans App::run) """
        if not self.is_dirty(): return
        fill_rect(0, 0, SCREEN_WIDTH, SCREEN_HEIGHT, COLOR_BG)
        draw_string("<3X1T ?/>", (SCREEN_WIDTH - 9 * 10) // 2, 30, COLOR_TITLE, COLOR_BG)
        draw_string("[H0M3]: >N0 ", (SCREEN_WIDTH - 11 * 10) // 2, 120, COLOR_TITLE, COLOR_BG)
        draw_string("[ 0K ]: >Y3S", (SCREEN_WIDTH - 11 * 10) // 2, 140, COLOR_TITLE, COLOR_BG)
        return super().render()

class Game(alpha.Scene):
    def __init__(self):
        super().__init__()

        # NOTE: Classes requiring attributes of app (eventbus, ...) must be create in `on_start` overrided method
        self.__snake: Snake        = None
        self.__apple: Apple        = None
        self.__last : float | None = None
        self.__score: int          = 0
        self.__app  : alpha.App    = None

    # NOTE: Callbacks pour les events
    def __update_score(self, evt: alpha.Event):
        """ Update the score """
        self.__score += evt.data.get("ammount", 1)
        self.mark_dirty()

    def __on_game_over(self, evt: alpha.Event):
        """ Callback on game over """
        self.__app.scenes.change(GameOver(), self.__app)

    def __on_reset_dt(self, evt: alpha.Event):
        """ Reset the dt """
        self.__last = monotonic()

    def on_start(self, app: alpha.App):
        self.__apple = Apple(app.events)
        self.__snake = Snake(app.events)
        self.__app   = app
        print("Game scene entered")

        app.events.subscribe(self.__update_score, SCORE_SHOULD_INCREASE, APPLE_EATEN)
        app.events.subscribe(self.__on_game_over, GAME_OVER)
        app.events.subscribe(self.__on_reset_dt, RESET_DT)

    def on_dispose(self, app):
        print("Game scene exited")

        # NOTE: Clear l'event bus
        return super().on_dispose(app)

    def update(self, app: alpha.App):
        """ Update de la scene actuelle, appelé à chaque itération de la boucle de jeu (dans App::run) """
        # NOTE: Si on vient de relacher la touche "HOME", on pousse la scene "ShouldExitGame"
        if app.keyboard.release(KEY_HOME):
            # NOTE: On "push" la scene. la scene actuelle reste dans l'état normal, on pourrait y revenir après
            app.scenes.push(ShouldExitGame(), app)

        # NOTE: On surveille les clés "LEFT", "UP", "DOWN" et "RIGHT". Avec Keyboard::press, on regarde si on vient de les presser
        # FIXME: This should be done with events ??
        if app.keyboard.press(KEY_LEFT):
            self.__snake.update_dir(DIR_LEFT)
        elif app.keyboard.press(KEY_RIGHT):
            self.__snake.update_dir(DIR_RIGHT)
        elif app.keyboard.press(KEY_UP):
            self.__snake.update_dir(DIR_UP)
        elif app.keyboard.press(KEY_DOWN):
            self.__snake.update_dir(DIR_DOWN)

        # NOTE: Update classique

        # NOTE: Calcul du delta T
        now = monotonic()
        dt  = now - self.__last if self.__last is not None else 0
        if (self.__snake.update(dt)):
            # NOTE: On marque la scene a "dirty" pour la redessiner: le serpent c'est déplacé
            self.mark_dirty()
        if self.__snake.pos() == self.__apple.pos():
            # NOTE: On dispatch l'event "APPLE_EATEN": les subscribers déclencheront leurs callbacks
            app.events.dispatch(APPLE_EATEN)
        self.__last = now

    def render(self):
        """ Rendu de la scene actuelle, appelé à chaque itération de la boucle de jeu (dans App::run) """
        # NOTE: Si la scene n'est pas "dirty", on ne dessine rien
        if not self.is_dirty():
            return
        # NOTE: Sinon, on dessine tout comme normalement
        fill_rect(0, 0, SCREEN_WIDTH, SCREEN_HEIGHT, COLOR_GAME_BG)
        draw_string(f"$>{self.__score}", 2, 2, COLOR_TITLE, COLOR_GAME_BG)
        self.__snake.render()
        self.__apple.render()
        # NOTE: Marque la scene comme "clean" après un rendu
        super().render()

class TitleScreen(alpha.Scene):
    def __init__(self) -> None:
        """ Init de notre scene """
        super().__init__()

    def on_start(self, app: alpha.App) -> None:
        """ Appelé quand la scene est créée (SceneManager::change() / SceneManager::push()) """
        # NOTE: Normalement, les éléments de la scenes nécessitants un accès aux éléments de notre app sont initialisés ici
        print("TitleScreen entered")

    def on_dispose(self, app: alpha.App) -> None:
        """ Appelé quand la scene est quittée (SceneManager::change() / SceneManager::pop())"""
        print("TitleScreen exited")

        # NOTE: Clear l'event bus (pour éviter les "dandlings references")
        return super().on_dispose(app)

    def update(self, app: alpha.App) -> None:
        """ Update de la scene actuelle, appelé à chaque itération de la boucle de jeu (dans App::run) """
        # NOTE: Si on vient de relacher la touche OK, on change de scene, vers "Game"
        if app.keyboard.release(KEY_OK):
            app.scenes.change(Game(), app)

    def render(self) -> None:
        """ Rendu de la scene actuelle, appelé à chaque itération de la boucle de jeu (dans App::run) """
        # NOTE: Si la scene n'est pas "dirty", on ne dessine rien
        if not self.is_dirty():
            return
        # NOTE: Sinon, on dessine tout normallement
        fill_rect(0, 0, SCREEN_WIDTH, SCREEN_HEIGHT, COLOR_BG)
        draw_string("<Cyb3rSn4k3/>", (SCREEN_WIDTH - 13 * 10) // 2, 20, COLOR_TITLE, COLOR_BG)
        draw_string("b1g-2027", (SCREEN_WIDTH - 8 * 10) // 2, 40, COLOR_TITLE, COLOR_BG)
        draw_string("> PR3SS 0K <", (SCREEN_WIDTH - 12 * 10) // 2, 120, COLOR_TITLE, COLOR_BG)
        # NOTE: Remet la scene a "clean" une fois tout dessiné
        super().render()

def main(debug: bool = False):
    # NOTE: Creation de l'application, en mode debug ou non
    app: alpha.App = alpha.App(debug)

    # NOTE: On change la scene (None -> instance de TitleScreen)
    app.scenes.change(TitleScreen(), app)

    # NOTE: On lance l'application (la game loop est dans l'app)
    app.run()

main(False)
