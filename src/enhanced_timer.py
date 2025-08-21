''' TO REWORK, threads are nice, but maybe not exagerate '''
#! /usr/bin/env python3

import threading
import time
import subprocess


class enhanced_timer(threading.Thread):

    def __init__(self, name, duration, command):
        """
        Constructor of the enhanced_timer class. The command-line call will be lauch on timer expiration.

        Args:
            thread_id (int): A unique identifier for the thread.
            duration (int): duration of the timer.
            command (string): Command that will be run on timerexpiration.
        """
        threading.Thread.__init__(self)
        self.name = name
        self.duration = duration
        self.command = command
        self.__evt_reset = threading.Event()
        self.__evt_stop = threading.Event()
        self.__restart = True
        self.is_timer_running = False

    def stop(self):
        self.__evt_stop.set()

    def reset(self):
        if self.is_timer_running:
            # print("Timer is running")
            self.__evt_reset.set()
        else:
            # print("timer ended")
            self.__restart = True

    def run(self):
        while self.__restart:
            # This cycle allow to restart the timer whenever I trigger it again after the timer expiration, but before subprocess returns.
            self.__restart = False
            self.__timer_core()

    def __timer_core(self):
        cont = 0
        # end_time = time.time() + self.durata
        self.is_timer_running = True
        while cont < self.duration:
            # while time.time() > end_time:
            time.sleep(1)
            cont = cont + 1
            # print(cont)

            if self.__evt_stop.is_set():
                self.__evt_stop.clear()
                break

            if self.__evt_reset.is_set():
                self.__evt_reset.clear()
                cont = 0
                # end_time = time.time() + self.durata

        # print("Exec timer " + self.name)
        self.is_timer_running = False
        subprocess.Popen(self.command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        # subprocess.Popen(["echo", "ciao"])


if __name__ == '__main__':
    # TEST Timers
    timer1 = enhanced_timer("0", 2, ["echo", "test_timer_0"])
    timer1.start()
    time.sleep(1)
    print("test 1, after sleep")
    timer1.join()

    timer2 = enhanced_timer("1", 10, ["echo", "test_timer_1"])
    timer2.start()
    time.sleep(5)
    print("test 2, timer_2 reset")
    timer2.reset()
    time.sleep(5)
    print("test 2, after sleep")
    timer2.join()

    timer3 = enhanced_timer("2", 100, ["echo", "test_timer_2"])
    timer3.start()
    time.sleep(5)
    print("Setting stop")
    timer3.stop()
    print("test 3, stop")
    print("end")
    timer3.join()
