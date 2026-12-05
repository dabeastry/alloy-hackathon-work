from time import monotonic, sleep
from gpiozero import AngularServo

# 0.0 = instant full-speed launch (zero loop overhead)
# > 0.0 = smooth slow-motion sweep over that many seconds (e.g., 1.5)
DELAY_FACTOR = 0.3

START_ANGLE = 132
LAUNCH_ANGLE = 50.0

servo1 = AngularServo(
    17,
    min_angle=0,
    max_angle=180,
    min_pulse_width=0.0005,
    max_pulse_width=0.0025,
)
servo2 = AngularServo(
    27,
    min_angle=0,
    max_angle=180,
    min_pulse_width=0.0005,
    max_pulse_width=0.0025,
)


def set_angle(angle):
    servo1.angle = angle
    servo2.angle = angle


def launch(start, target, delay_factor):
    if delay_factor <= 0:
        set_angle(target)
        return

    start_time = monotonic()
    delta = target - start

    while True:
        elapsed = monotonic() - start_time
        if elapsed >= delay_factor:
            set_angle(target)
            break

        progress = elapsed / delay_factor
        set_angle(start + (delta * progress))
        sleep(0.005)  # 200 Hz update rate for smooth, non-choppy travel


try:
    while True:
        set_angle(START_ANGLE)
        sleep(5)

        launch(START_ANGLE, LAUNCH_ANGLE, DELAY_FACTOR)
        sleep(1)

except KeyboardInterrupt:
    pass
finally:
    servo1.detach()
    servo2.detach()