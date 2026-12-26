"""Measure Chaser step throughput and preview observations with OpenCV."""

import time

import cv2

from cenv.cenv import CEnv

env = CEnv("games/chaser/build/libChaser.so")

print(env.observation_space)

obs, info = env.reset()

average = 0.0

cv2.namedWindow("Debug", cv2.WINDOW_NORMAL)

for i in range(1000000):
    start = time.perf_counter()
    obs, reward, term, trunc, info = env.step(env.action_space.sample())
    end = time.perf_counter()

    fps = 1.0 / (end - start)

    if average == 0.0:
        average = fps
    else:
        average += 0.01 * (fps - average)

    if i % 1000 == 0:
        print(average)

    obs_screen = obs["screen"].copy().reshape((64, 64, 3))

    if i % 1000 == 0:
        cv2.imshow("Debug", obs_screen)
        cv2.waitKey(1)

    if term:
        print("Resetting...")
        obs, info = env.reset()
