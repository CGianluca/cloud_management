#! /usr/bin/env python3

import time
from src.enhanced_timer import enhanced_timer


class command_queue():
    ''' This class manages the list of the commands to exec '''
    time = 120

    def __init__(self):
        self.__timer_list = []
        self.__command = 0
        self.__cont = 0
        self.__file_name = ""
        pass

    def add_element(self, file_name, command):
        reset_flag = False
        for timer in self.__timer_list:
            if timer.is_alive():
                if file_name == timer.name:
                    # print("Reset the timer")
                    timer.reset()
                    reset_flag = True
            else:
                print("Remove and create new one")
                self.__timer_list.remove(timer)

        if not reset_flag:
            # print("Creating a timer")
            t = enhanced_timer(file_name, self.time, command)
            t.start()
            self.__timer_list.append(t)
            self.__cont = self.__cont + 1

    def kill_queue(self):
        # self.__command = 1
        for timer in self.__timer_list:
            print(timer.name)
            timer.stop()

        for timer in self.__timer_list:
            timer.join()

        self.__timer_list.clear()

    def clean_timer_list(self):
        for timer in self.__timer_list:
            if not timer.is_alive():
                self.__timer_list.remove(timer)

    def print_class(self):
        self.clean_timer_list()
        for timer in self.__timer_list:
            print(timer.name, timer.is_timer_running)


if __name__ == '__main__':
    print("Testing command_queue")
    q1 = command_queue()
    # q1.start()

    q1.add_element("file1")
    time.sleep(6)
    q1.add_element("file1")
    time.sleep(4.5)
    print("Second sleep")
    q1.print_class()
    time.sleep(2)
    print("End sleep")
    q1.kill_queue()
