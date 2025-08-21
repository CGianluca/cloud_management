#! /usr/bin/env python3

"""Logger class

This class is used to log messages and warngings
"""

import builtins as __builtin__
import os
from colorama import Fore

class Singleton(type):
    _instances = {}
    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            cls._instances[cls] = super(Singleton, cls).__call__(*args, **kwargs)
        return cls._instances[cls]

class Logger(metaclass=Singleton):

    def __init__(self):
        self.log_file = ""
        self.run_on_file = ""

    def setup(self, run_on_file, log_file):
        """Set the log behaviour.

        Used to decide the behaviour of the logger:
            run_on_file : True to append on the log_file, False to use the normal output.
            log_file : file where write to logs.
        """
        self.run_on_file = run_on_file
        self.log_file = log_file
        try:
            os.makedirs(os.path.dirname(self.log_file), exist_ok=True)
            open(self.log_file, 'w+').close()
            return True
        except OSError:
            print(Fore.RED + "ERROR -", Fore.WHITE, "Cannot open the directory.")
            return False

    def __create_string(self, val, *args, **kwargs):
        string = val + ' '
        for v in args:
            string = string + v + ' '
        string = string + '\n'
        return string

    def Message(self, *args, **kwargs):
        """Print a message.

        A message will be printed on the output according to the run_on_file flag.
        """
        if self.run_on_file:
            with open(self.log_file, 'a') as file:
                file.write(self.__create_string("MESSAGE -", *args, **kwargs))
        else:
            __builtin__.print(Fore.CYAN + "MESSAGE -", Fore.WHITE, *args, **kwargs)

    def Error(self, *args, **kwargs):
        """Print a message.

        A message will be printed on the output according to the run_on_file flag.
        """
        if self.run_on_file:
            with open(self.log_file, 'a') as file:
                file.write(self.__create_string("ERROR -", *args, **kwargs))
        else:
            __builtin__.print(Fore.RED + "ERROR -", Fore.WHITE, *args, **kwargs)


if __name__ == '__main__':
    print("start")
    log = Logger()
    log.setup(True, 'prova.txt')
    log.Message("ciao")
    log.Message("ciao1", "ciao2", "ciao3")
    log.Error("ciao1", "ciao2", "ciao3")
