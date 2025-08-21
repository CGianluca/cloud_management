#! /usr/bin/env python3

"""Main class.

This code will:
    1) read config file
    2) create command queue
    3) run initial syncronization
    4) run listening group
"""

from src.state_machine import state_machine
from src.logger import Logger
import json

if __name__ == '__main__':

    configuration = ''
    try:
        with open("configuration.json", mode="r") as file:
            configuration = json.load(file)

    except OSError:
        print("Could not open/read the file: nome file")
        exit

    log_file = ''
    if "options" in configuration.keys():
        if "log_file" in configuration["options"].keys():
            log_file = configuration["options"]["log_file"]

    log = Logger()
    if not log.setup(False, log_file):
        exit

    sm = state_machine(configuration)
    sm.run()
