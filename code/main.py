from . import setup,tools
from . scenes import main_menu,load_screen,level1,planet,asteroid
from . import constants as c


def main():
    """Add scenes to control here."""
    run_it = tools.SceneManager(setup.ORIGINAL_CAPTION)
    scene_dict = {c.MAIN_MENU: main_menu.Menu(),
                  c.LOAD_SCREEN: load_screen.LoadScreen(),
                  c.TIME_OUT: load_screen.TimeOut(),
                  c.GAME_OVER: load_screen.GameOver(),
                  c.LEVEL1: level1.Level1(),
                  c.PLANET : planet.Planet(),
                  c.SMALL_PLANET: planet.SmallPlanet(),
                  c.ASTEROID: asteroid.Asteroid()}

    run_it.setup_scenes(scene_dict, c.PLANET)
    run_it.main()



