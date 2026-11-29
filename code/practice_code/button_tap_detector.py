from .. import constants as c
import time

class ButtonTapDetector:
    
    def __init__(self, button_id, dt_max):
        self.button_mask = 1 << button_id
        self.dt_max = dt_max
        self.t_last = time.time() - dt_max

    def is_gesture_valid(self):
        t = time.time()
        dt = t - self.t_last
        return dt < self.dt_max

    def update(self,button_pressed):
        if button_pressed:
            self.t_last = time.time()
            
            
            